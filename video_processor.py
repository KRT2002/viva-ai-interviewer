"""
Video Processor (Phase 2)
Handles all video processing:
  - Frame extraction via OpenCV
  - OCR on frames via pytesseract
  - Audio extraction via moviepy
  - Audio transcription via Groq Whisper

TODO: PHASE 3 - Replace upload-based processing with real-time screen capture.
  Instead of loading a saved video file, Phase 3 will:
  - Use mss or pyautogui to capture live screen frames at FRAME_INTERVAL_SEC
  - Continuously buffer mic audio using sounddevice input stream
  - Feed frames + audio chunks into this same pipeline incrementally
  - This allows questions to be asked while the presentation is still ongoing
  Only makes sense once the interview UI supports concurrent capture + Q&A.
"""

import os
import tempfile
import cv2
import pytesseract
from PIL import Image
import numpy as np
from moviepy import VideoFileClip
from groq import Groq

from config import GROQ_API_KEY, WHISPER_MODEL, FRAME_INTERVAL_SEC

client = Groq(api_key=GROQ_API_KEY)


def extract_frames(video_path: str) -> list:
    """
    Extracts one frame every FRAME_INTERVAL_SEC seconds from the video.
    Returns list of frames as numpy arrays.
    """
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_interval = int(fps * FRAME_INTERVAL_SEC)

    frames = []
    frame_idx = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        if frame_idx % frame_interval == 0:
            frames.append(frame)
        frame_idx += 1

    cap.release()
    return frames


def ocr_frames(frames: list) -> str:
    """
    Runs pytesseract OCR on each frame.
    Returns deduplicated, cleaned combined text from all frames.
    """
    seen_lines = set()
    all_text = []

    for frame in frames:
        # Convert BGR (OpenCV) → RGB (PIL)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb)

        text = pytesseract.image_to_string(pil_image)
        for line in text.splitlines():
            line = line.strip()
            if line and line not in seen_lines and len(line) > 3:
                seen_lines.add(line)
                all_text.append(line)

    return "\n".join(all_text)


def extract_audio(video_path: str) -> str:
    """
    Extracts audio track from video and saves as a temp .wav file.
    Returns path to the saved .wav file.
    """
    clip = VideoFileClip(video_path)

    if clip.audio is None:
        clip.close()
        raise ValueError("Video has no audio track.")

    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    audio_path = tmp.name
    tmp.close()

    clip.audio.write_audiofile(audio_path, fps=16000, logger=None)
    clip.close()
    return audio_path


def transcribe_audio(audio_path: str) -> str:
    """
    Sends .wav file to Groq Whisper for transcription.
    Returns transcribed text string.
    """
    with open(audio_path, "rb") as f:
        response = client.audio.transcriptions.create(
            model=WHISPER_MODEL,
            file=f,
            response_format="text",
        )
    return response.strip()


def process_video(video_path: str) -> dict:
    """
    Full pipeline: video → (OCR text + audio transcript).
    Returns dict with keys: screen_text, audio_transcript.
    Falls back gracefully if either step fails.
    """
    screen_text = ""
    audio_transcript = ""
    errors = []

    # Step 1: Frame extraction + OCR
    try:
        frames = extract_frames(video_path)
        screen_text = ocr_frames(frames)
    except Exception as e:
        errors.append(f"OCR failed: {e}")

    # Step 2: Audio extraction + Whisper transcription
    audio_path = None
    try:
        audio_path = extract_audio(video_path)
        audio_transcript = transcribe_audio(audio_path)
    except Exception as e:
        errors.append(f"Audio transcription failed: {e}")
    finally:
        if audio_path and os.path.exists(audio_path):
            os.remove(audio_path)

    if errors:
        print(f"[video_processor] Warnings: {'; '.join(errors)}")

    return {
        "screen_text": screen_text,
        "audio_transcript": audio_transcript,
    }