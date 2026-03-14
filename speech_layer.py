"""
Speech Layer
Phase 1: TTS via pyttsx3 (offline).
Phase 2: Mic recording via sounddevice + Groq Whisper STT for student answers.
"""

import os
import tempfile
import pyttsx3
import sounddevice as sd
import soundfile as sf
import numpy as np
from groq import Groq

from config import GROQ_API_KEY, WHISPER_MODEL, MIC_RECORD_SECONDS, MIC_SAMPLE_RATE

client = Groq(api_key=GROQ_API_KEY)


def speak_question(question_text: str) -> None:
    """
    Converts question text to speech and plays it aloud.
    Uses pyttsx3 offline TTS engine.
    """
    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", 160)
        engine.setProperty("volume", 1.0)
        engine.say(question_text)
        engine.runAndWait()
        engine.stop()
    except Exception as e:
        print(f"[speech_layer] TTS failed: {e}. Question shown as text only.")


def capture_and_transcribe() -> str | None:
    """
    Phase 2: Records student's spoken answer via microphone.
    - Records for MIC_RECORD_SECONDS (or until silence detected)
    - Saves to temp .wav file
    - Sends to Groq Whisper for transcription
    - Returns transcribed text, or None on any failure (falls back to textarea)
    """
    try:
        print(f"[speech_layer] Recording for up to {MIC_RECORD_SECONDS} seconds...")

        audio_data = sd.rec(
            int(MIC_RECORD_SECONDS * MIC_SAMPLE_RATE),
            samplerate=MIC_SAMPLE_RATE,
            channels=1,
            dtype="float32",
        )
        sd.wait()  # block until recording is done

        # Check if audio has any signal (not just silence)
        if np.abs(audio_data).max() < 0.01:
            print("[speech_layer] No audio signal detected, falling back to text.")
            return None

        # Save to temp .wav
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        audio_path = tmp.name
        tmp.close()
        sf.write(audio_path, audio_data, MIC_SAMPLE_RATE)

        # Transcribe via Groq Whisper
        with open(audio_path, "rb") as f:
            response = client.audio.transcriptions.create(
                model=WHISPER_MODEL,
                file=f,
                response_format="text",
            )

        os.remove(audio_path)
        transcribed = response.strip()

        if not transcribed:
            return None

        print(f"[speech_layer] Transcribed: {transcribed}")
        return transcribed

    except Exception as e:
        print(f"[speech_layer] Mic capture/transcription failed: {e}. Falling back to text.")
        return None

    # TODO: PHASE 3 - Replace fixed-duration recording with VAD (voice activity detection)
    # Use webrtcvad or silero-vad to stop recording automatically when student stops speaking
    # This removes the fixed MIC_RECORD_SECONDS limit and feels more natural