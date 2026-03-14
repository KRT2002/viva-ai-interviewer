"""
Interview Layer
Handles question generation via Groq (Llama).
Integrates with speech_layer for TTS output and (Phase 2) STT input.
"""

from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL, MAX_QUESTIONS
from speech_layer import speak_question, capture_and_transcribe

client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = """You are an expert technical interviewer evaluating a student's project presentation.
You have been given the project description and the student's opening explanation.
Your job is to ask sharp, relevant, context-aware questions to assess:
- Technical depth and understanding
- Clarity of thought
- Originality of the solution
- How well they understand their own implementation

Rules:
- Ask ONE question at a time.
- Keep questions concise and clear.
- Base follow-up questions on the student's previous answers AND the project context.
- Do not repeat questions.
- Do not give hints or feedback during the interview.
- Return ONLY the question text, nothing else.
"""


def _build_context_block(context: dict) -> str:
    return f"""Project Description:
{context['project_description']}

Student's Opening Explanation:
{context['opening_explanation']}
"""


def generate_first_question(context: dict) -> str:
    """
    Generates the opening interview question based on project context.
    Also speaks it aloud via speech_layer.
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"{_build_context_block(context)}\n\nAsk the first interview question.",
        },
    ]
    response = client.chat.completions.create(model=GROQ_MODEL, messages=messages)
    question = response.choices[0].message.content.strip()
    speak_question(question)
    return question


def generate_next_question(context: dict, conversation_history: list) -> str | None:
    """
    Generates the next question based on context + full Q&A history so far.
    Returns None when MAX_QUESTIONS has been reached.
    Also speaks the question aloud via speech_layer.
    """
    questions_asked = len([m for m in conversation_history if m["role"] == "assistant"])

    if questions_asked >= MAX_QUESTIONS:
        return None

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"{_build_context_block(context)}\n\nHere is the interview so far:",
        },
    ] + conversation_history + [
        {
            "role": "user",
            "content": "Ask the next follow-up question based on the student's last answer and the project context.",
        }
    ]

    response = client.chat.completions.create(model=GROQ_MODEL, messages=messages)
    question = response.choices[0].message.content.strip()
    speak_question(question)
    return question


def get_student_answer(typed_answer: str = None) -> str:
    """
    Phase 1: Returns typed answer directly.
    Phase 2: Tries STT first, falls back to typed answer.
    """
    # TODO: PHASE 2 - Uncomment below to enable voice answers
    # transcribed = capture_and_transcribe()
    # if transcribed:
    #     return transcribed
    return typed_answer or ""
