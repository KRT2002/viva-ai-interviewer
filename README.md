# AI Interviewer — Phase 1

## Setup

```bash
# 1. Create virtual environment
uv venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 2. Install dependencies
uv pip install -r requirements.txt

# 3. Add your Groq API key
cp .env.example .env
# Edit .env and paste your GROQ_API_KEY

# 4. Run
streamlit run app.py
```

## Configuration
Edit `.env` to change behaviour:
| Variable | Default | Description |
|---|---|---|
| `GROQ_API_KEY` | — | Your Groq API key |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model to use |
| `MAX_QUESTIONS` | `5` | Max interview questions (also adjustable in UI) |

## Phase 1 Inputs
- Paste project description / slides / code as text
- Type opening explanation
- Type answers to each question
- AI speaks questions aloud via TTS (pyttsx3)

## Phase 2 (coming)
- Screen capture → OCR for project content
- Mic → Groq Whisper STT for student answers
- Better TTS voice via ElevenLabs/Groq
