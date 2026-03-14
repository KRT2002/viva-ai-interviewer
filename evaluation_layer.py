"""
Evaluation Layer
Single Groq call at end of interview.
Scores student on 4 criteria and generates feedback report.
"""

from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL, EVALUATION_CRITERIA
import json

client = Groq(api_key=GROQ_API_KEY)

EVAL_SYSTEM_PROMPT = """You are an expert evaluator assessing a student's project presentation interview.
You will be given the project context and the full Q&A transcript.

Score the student on each of the following criteria out of 10:
1. Technical Depth
2. Clarity of Explanation
3. Originality
4. Understanding of Implementation

For each criterion provide:
- score (integer 0-10)
- reasoning (2-3 sentences explaining why)

Also provide an overall_feedback paragraph summarizing the student's performance.

Respond ONLY with a valid JSON object in this exact format:
{
  "scores": {
    "Technical Depth": {"score": 0, "reasoning": "..."},
    "Clarity of Explanation": {"score": 0, "reasoning": "..."},
    "Originality": {"score": 0, "reasoning": "..."},
    "Understanding of Implementation": {"score": 0, "reasoning": "..."}
  },
  "overall_feedback": "..."
}
"""


def _build_transcript(conversation_history: list) -> str:
    transcript = ""
    q_num = 1
    i = 0
    while i < len(conversation_history):
        if conversation_history[i]["role"] == "assistant":
            transcript += f"Q{q_num}: {conversation_history[i]['content']}\n"
            if i + 1 < len(conversation_history) and conversation_history[i + 1]["role"] == "user":
                transcript += f"A{q_num}: {conversation_history[i + 1]['content']}\n\n"
                i += 2
            else:
                i += 1
            q_num += 1
        else:
            i += 1
    return transcript


def evaluate_interview(context: dict, conversation_history: list) -> dict:
    """
    Takes full Q&A history and project context.
    Returns structured evaluation with scores, reasoning, and overall feedback.
    """
    transcript = _build_transcript(conversation_history)

    prompt = f"""Project Description:
{context['project_description']}

Student's Opening Explanation:
{context['opening_explanation']}

Interview Transcript:
{transcript}

Now evaluate the student based on the criteria."""

    messages = [
        {"role": "system", "content": EVAL_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]

    response = client.chat.completions.create(model=GROQ_MODEL, messages=messages)
    raw = response.choices[0].message.content.strip()

    # Strip markdown fences if model adds them
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    result = json.loads(raw)
    return result


def compute_total_score(evaluation: dict) -> int:
    """Returns sum of all 4 scores out of 40."""
    return sum(v["score"] for v in evaluation["scores"].values())
