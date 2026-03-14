import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
MAX_QUESTIONS = int(os.getenv("MAX_QUESTIONS", "5"))

# Phase 2: video processing
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "whisper-large-v3")
FRAME_INTERVAL_SEC = int(os.getenv("FRAME_INTERVAL_SEC", "5"))  # extract 1 frame every N seconds

# Phase 2: mic recording
MIC_RECORD_SECONDS = int(os.getenv("MIC_RECORD_SECONDS", "30"))  # max seconds to record answer
MIC_SAMPLE_RATE = int(os.getenv("MIC_SAMPLE_RATE", "16000"))     # 16kHz required by Whisper

EVALUATION_CRITERIA = [
    "Technical Depth",
    "Clarity of Explanation",
    "Originality",
    "Understanding of Implementation",
]