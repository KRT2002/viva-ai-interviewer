"""
app.py - Streamlit Orchestrator
Manages session state across 3 screens:
  Screen 1: Project Input
  Screen 2: Interview Loop
  Screen 3: Evaluation Report
"""

import streamlit as st
from input_layer import process_inputs
from interview_layer import generate_first_question, generate_next_question, get_student_answer
from evaluation_layer import evaluate_interview, compute_total_score
from config import MAX_QUESTIONS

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
    st.caption("Phase 1 — Text Input Mode")
    st.divider()

    st.subheader("Step 1: Describe your project")
    project_description = st.text_area(
        "Paste your project description, slides content, or code snippets",
        height=200,
        placeholder="e.g. We built a real-time object detection system using YOLOv8...",
    )

    st.subheader("Step 2: Your opening explanation")
    opening_explanation = st.text_area(
        "Explain your project in your own words (as if speaking to the interviewer)",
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

        with st.spinner("Preparing your interview..."):
            # Store max_q override in session
            st.session_state["max_questions_override"] = int(max_q)
            context = process_inputs(project_description, opening_explanation)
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

    # Show current question
    st.subheader(f"Q{q_count}:")
    st.info(st.session_state["current_question"])

    st.caption("🔊 Question has been spoken aloud via TTS.")

    # Answer input
    answer = st.text_area(
        "Your answer",
        height=150,
        key=f"answer_{st.session_state['answer_input_key']}",
        placeholder="Type your answer here...",
    )

    col1, col2 = st.columns([3, 1])

    with col1:
        submit = st.button("Submit Answer ➜", use_container_width=True, type="primary")

    with col2:
        end_early = st.button("End Interview", use_container_width=True)

    if end_early:
        _finalize_interview()
        return

    if submit:
        if not answer.strip():
            st.warning("Please type your answer before submitting.")
            return

        student_answer = get_student_answer(typed_answer=answer.strip())

        # Append answer to history
        st.session_state["conversation_history"].append(
            {"role": "user", "content": student_answer}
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
