import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
MAX_QUESTIONS = int(os.getenv("MAX_QUESTIONS", "5"))

EVALUATION_CRITERIA = [
    "Technical Depth",
    "Clarity of Explanation",
    "Originality",
    "Understanding of Implementation",
]
