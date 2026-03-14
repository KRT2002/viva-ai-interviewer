"""
app.py - Streamlit Orchestrator
Manages session state across 3 screens:
  Screen 1: Project Input
  Screen 2: Interview Loop
  Screen 3: Evaluation Report
"""

import streamlit as st
from input_layer import process_inputs, process_video_input
from interview_layer import generate_first_question, generate_next_question, get_student_answer
from evaluation_layer import evaluate_interview, compute_total_score
from config import MAX_QUESTIONS
import tempfile
import os

st.set_page_config(page_title="AI Interviewer", page_icon="🎤", layout="centered")

# ── Session state init ────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "screen": "input",          # input | interview | report
        "context": None,
        "conversation_history": [], # list of {role, content} dicts
        "current_question": None,
        "question_count": 0,
        "evaluation": None,
        "answer_input_key": 0,      # used to reset textarea after each submit
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()


# ── Screen 1: Project Input ───────────────────────────────────────────────────
def screen_input():
    st.title("🎤 AI Interview System")
    st.caption("Phase 2 — Video Upload Mode")
    st.divider()

    mode = st.radio(
        "Input mode",
        ["📹 Upload presentation video", "📝 Manual text input (Phase 1 fallback)"],
        horizontal=True,
    )

    context = None

    # ── Video upload mode ──
    if mode == "📹 Upload presentation video":
        st.subheader("Upload your presentation video")
        st.caption("Screen recording with your voice narration. Supported: mp4, webm, mov.")
        video_file = st.file_uploader("Choose video file", type=["mp4", "webm", "mov"])

        description_override = st.text_area(
            "Optional: Add project description (used if OCR extracts too little from video)",
            height=100,
            placeholder="e.g. We built a real-time object detection system using YOLOv8...",
        )

        max_q = st.number_input(
            "Max questions in this session",
            min_value=1, max_value=10, value=MAX_QUESTIONS, step=1
        )
        st.session_state["max_questions_override"] = int(max_q)

        if video_file and st.button("🚀 Process Video & Start Interview", use_container_width=True, type="primary"):
            with tempfile.NamedTemporaryFile(suffix=os.path.splitext(video_file.name)[1], delete=False) as tmp:
                tmp.write(video_file.read())
                tmp_path = tmp.name
            try:
                with st.spinner("🎬 Extracting screen content via OCR..."):
                    context = process_video_input(tmp_path, description_override)
                # Store in session so confirm button can access it on next rerun
                st.session_state["processed_video_context"] = context
                st.rerun()
            except Exception as e:
                st.error(f"Video processing failed: {e}. Please try manual text input.")
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)

        # Rendered on the rerun after processing completes
        if st.session_state.get("processed_video_context"):
            context = st.session_state["processed_video_context"]
            st.success("✅ Video processed successfully!")
            with st.expander("📄 Preview extracted content"):
                st.markdown("**Screen content (OCR):**")
                st.text(context["_raw_screen_text"] or "— Nothing extracted —")
                st.markdown("**Your speech (Whisper transcript):**")
                st.text(context["_raw_audio_transcript"] or "— Nothing extracted —")

            if st.button("✅ Looks good — Start Interview", use_container_width=True, type="primary"):
                st.session_state.pop("processed_video_context", None)
                _launch_interview(context, st.session_state["max_questions_override"])

    # ── Manual text fallback ──
    else:
        st.subheader("Step 1: Describe your project")
        project_description = st.text_area(
            "Paste your project description, slides content, or code snippets",
            height=200,
            placeholder="e.g. We built a real-time object detection system using YOLOv8...",
        )

        st.subheader("Step 2: Your opening explanation")
        opening_explanation = st.text_area(
            "Explain your project in your own words",
            height=150,
            placeholder="e.g. Our project solves the problem of...",
        )

        max_q = st.number_input(
            "Max questions in this session",
            min_value=1, max_value=10, value=MAX_QUESTIONS, step=1
        )

        st.divider()

        if st.button("🚀 Start Interview", use_container_width=True, type="primary"):
            if not project_description.strip() or not opening_explanation.strip():
                st.error("Please fill in both fields before starting.")
                return
            context = process_inputs(project_description, opening_explanation)
            _launch_interview(context, int(max_q))


def _launch_interview(context: dict, max_q: int):
    with st.spinner("Preparing your first question..."):
        st.session_state["max_questions_override"] = max_q
        st.session_state["context"] = context
        question = generate_first_question(context)
        st.session_state["current_question"] = question
        st.session_state["question_count"] = 1
        st.session_state["conversation_history"].append(
            {"role": "assistant", "content": question}
        )
        st.session_state["screen"] = "interview"
        st.rerun()


# ── Screen 2: Interview Loop ──────────────────────────────────────────────────
def screen_interview():
    max_q = st.session_state.get("max_questions_override", MAX_QUESTIONS)
    q_count = st.session_state["question_count"]

    st.title("🎤 AI Interviewer")
    st.progress(q_count / max_q, text=f"Question {q_count} of {max_q}")
    st.divider()

    st.subheader(f"Q{q_count}:")
    st.info(st.session_state["current_question"])
    st.caption("🔊 Question spoken aloud via TTS.")

    st.divider()

    # Answer mode: mic first, textarea as fallback
    st.subheader("Your Answer")

    col_mic, col_end = st.columns([3, 1])

    with col_mic:
        record = st.button("🎙️ Record Answer via Mic", use_container_width=True, type="primary")
    with col_end:
        end_early = st.button("End Interview", use_container_width=True)

    if end_early:
        _finalize_interview()
        return

    # Fallback textarea always visible
    typed_answer = st.text_area(
        "Or type your answer (used if mic recording fails or is skipped)",
        height=120,
        key=f"answer_{st.session_state['answer_input_key']}",
        placeholder="Type your answer here as fallback...",
    )

    if record:
        with st.spinner(f"🎙️ Recording... speak now (up to {st.session_state.get('mic_seconds', 30)}s, then auto-stops)"):
            transcribed = get_student_answer(typed_answer=None)

        if transcribed:
            st.success(f"✅ Transcribed: *{transcribed}*")
            st.session_state["pending_answer"] = transcribed
        else:
            st.warning("Mic recording failed or no audio detected. Please type your answer below and click Submit.")

    # Submit button — uses pending mic answer if available, else typed
    if st.button("Submit Answer ➜", use_container_width=True):
        final_answer = st.session_state.pop("pending_answer", None) or typed_answer.strip()

        if not final_answer:
            st.warning("Please record or type your answer before submitting.")
            return

        st.session_state["conversation_history"].append(
            {"role": "user", "content": final_answer}
        )

        with st.spinner("Thinking of next question..."):
            if q_count >= max_q:
                _finalize_interview()
                return

            next_q = generate_next_question(
                st.session_state["context"],
                st.session_state["conversation_history"],
            )

        if next_q is None:
            _finalize_interview()
        else:
            st.session_state["current_question"] = next_q
            st.session_state["question_count"] += 1
            st.session_state["conversation_history"].append(
                {"role": "assistant", "content": next_q}
            )
            st.session_state["answer_input_key"] += 1
            st.rerun()


def _finalize_interview():
    with st.spinner("Evaluating your performance..."):
        evaluation = evaluate_interview(
            st.session_state["context"],
            st.session_state["conversation_history"],
        )
        st.session_state["evaluation"] = evaluation
        st.session_state["screen"] = "report"
        st.rerun()


# ── Screen 3: Evaluation Report ───────────────────────────────────────────────
def screen_report():
    st.title("📊 Interview Report")
    st.divider()

    evaluation = st.session_state["evaluation"]
    total = compute_total_score(evaluation)

    # Total score banner
    pct = int((total / 40) * 100)
    if pct >= 75:
        grade_color = "green"
        grade_label = "Excellent"
    elif pct >= 50:
        grade_color = "orange"
        grade_label = "Good"
    else:
        grade_color = "red"
        grade_label = "Needs Improvement"

    st.markdown(
        f"""
        <div style="text-align:center; padding: 24px; border-radius: 12px;
                    background: {'#d4edda' if pct>=75 else '#fff3cd' if pct>=50 else '#f8d7da'};">
            <h1 style="color:{grade_color}; margin:0">{total} / 40</h1>
            <p style="font-size:1.2rem; margin:4px 0">{grade_label}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    # Per-criterion score cards
    st.subheader("Scores by Criteria")
    cols = st.columns(2)
    for i, (criterion, data) in enumerate(evaluation["scores"].items()):
        with cols[i % 2]:
            score = data["score"]
            color = "#28a745" if score >= 8 else "#fd7e14" if score >= 5 else "#dc3545"
            st.markdown(
                f"""
                <div style="border:1px solid #ddd; border-radius:10px; padding:16px; margin-bottom:12px;">
                    <h4 style="margin:0">{criterion}</h4>
                    <h2 style="color:{color}; margin:4px 0">{score} / 10</h2>
                    <p style="font-size:0.85rem; color:#555; margin:0">{data['reasoning']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()

    # Overall feedback
    st.subheader("Overall Feedback")
    st.success(evaluation["overall_feedback"])

    st.divider()

    # Q&A Transcript
    with st.expander("📝 View Full Interview Transcript"):
        history = st.session_state["conversation_history"]
        q_num = 1
        i = 0
        while i < len(history):
            if history[i]["role"] == "assistant":
                st.markdown(f"**Q{q_num}:** {history[i]['content']}")
                if i + 1 < len(history) and history[i + 1]["role"] == "user":
                    st.markdown(f"**A{q_num}:** {history[i + 1]['content']}")
                    i += 2
                else:
                    i += 1
                q_num += 1
                st.divider()
            else:
                i += 1

    if st.button("🔄 Start New Interview", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()


# ── Router ────────────────────────────────────────────────────────────────────
screen = st.session_state["screen"]

if screen == "input":
    screen_input()
elif screen == "interview":
    screen_interview()
elif screen == "report":
    screen_report()