"""
Speech Layer
Phase 1: TTS via pyttsx3 (offline, no API needed).
Phase 2 stubs: Groq Whisper STT for student voice answers.
"""

import pyttsx3


def speak_question(question_text: str) -> None:
    """
    Converts question text to speech and plays it aloud.
    Phase 1: Uses pyttsx3 offline TTS engine.
    """
    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", 160)
        engine.setProperty("volume", 1.0)
        engine.say(question_text)
        engine.runAndWait()
        engine.stop()
    except Exception as e:
        print(f"[speech_layer] TTS failed: {e}. Question will be shown as text only.")


# TODO: PHASE 2 - Wire this up to replace typed answer input
def capture_and_transcribe() -> str | None:
    """
    Records student's spoken answer via microphone.
    Sends audio to Groq Whisper STT API.
    Returns transcribed text, or None if unavailable (falls back to text input).
    """
    # Phase 2 implementation:
    # 1. Use sounddevice or pyaudio to record mic input
    # 2. Save as .wav file
    # 3. Send to Groq Whisper: client.audio.transcriptions.create(...)
    # 4. Return transcribed text string
    return None  # Phase 1: always returns None → app falls back to textarea
