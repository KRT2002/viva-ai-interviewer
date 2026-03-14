# AI Interviewer

## Setup

```bash
# 1. Create virtual environment
uv venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 2. Install dependencies
uv pip install -r requirements.txt

# 3. Install system dependency for OCR (required by pytesseract)
# macOS:
brew install tesseract
# Ubuntu/Debian:
sudo apt install tesseract-ocr
# Windows: download installer from https://github.com/UB-Mannheim/tesseract/wiki

# 4. Add your Groq API key
cp .env.example .env
# Edit .env and paste your GROQ_API_KEY

# 5. Run
streamlit run app.py
```

## Configuration
Edit `.env` to change behaviour:
| Variable | Default | Description |
|---|---|---|
| `GROQ_API_KEY` | — | Your Groq API key (used for Llama + Whisper) |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | LLM for question generation |
| `WHISPER_MODEL` | `whisper-large-v3` | Groq Whisper model for STT |
| `MAX_QUESTIONS` | `5` | Max interview questions (also adjustable in UI) |
| `FRAME_INTERVAL_SEC` | `5` | Extract 1 video frame every N seconds for OCR |
| `MIC_RECORD_SECONDS` | `30` | Max seconds to record mic answer per question |
| `MIC_SAMPLE_RATE` | `16000` | Audio sample rate (16kHz required by Whisper) |

## Phase 1 (text mode — always available as fallback)
- Paste project description + opening explanation as text
- Type answers to each question
- AI speaks questions aloud via pyttsx3 TTS

## Phase 2 (video upload mode)
- Upload screen recording (.mp4 / .webm / .mov) with voice narration
- System extracts slides/code via OCR (OpenCV + pytesseract)
- System transcribes your voice via Groq Whisper (free tier)
- AI speaks each question aloud
- Student answers via microphone (recorded + transcribed via Groq Whisper)
- Fallback to typed answer if mic fails at any point

## Phase 3 (planned — real-time live demo mode)
Real-time input extraction as the presentation is happening — no pre-recorded video needed.
Plan:
- Capture live screen frames using `mss` at `FRAME_INTERVAL_SEC` intervals → OCR on the fly
- Continuously buffer mic audio using `sounddevice` input stream → chunk and transcribe incrementally
- Context object is built progressively during the presentation
- Interview starts immediately after student signals they are done presenting
- This is a meaningful upgrade: same pipeline, just the input source changes from file to live streams