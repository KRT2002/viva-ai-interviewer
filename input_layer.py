"""
Input Layer
Phase 1: Accepts pasted project description + opening explanation as text.
Phase 2: Processes uploaded video — OCR for screen content, Whisper for speech.
"""

from video_processor import process_video


def process_inputs(project_description: str, opening_explanation: str) -> dict:
    """
    Phase 1: Cleans and structures raw text inputs into a context object.
    """
    return {
        "project_description": project_description.strip(),
        "opening_explanation": opening_explanation.strip(),
    }


def process_video_input(video_path: str, description_override: str = "") -> dict:
    """
    Phase 2: Processes an uploaded video file into the same context object
    that all downstream layers consume.

    - screen_text (OCR'd frames) → maps to project_description
    - audio_transcript (Whisper) → maps to opening_explanation
    - description_override: optional manual text to prepend to screen content
      (shown in UI as fallback if OCR yields too little text)
    """
    result = process_video(video_path)

    screen_text = result["screen_text"].strip()
    audio_transcript = result["audio_transcript"].strip()

    # If OCR returned very little, use manual override if provided
    if len(screen_text) < 100 and description_override.strip():
        screen_text = description_override.strip() + "\n\n[OCR output was minimal]\n" + screen_text

    return {
        "project_description": screen_text or "No screen content could be extracted.",
        "opening_explanation": audio_transcript or "No audio transcript could be extracted.",
        # Carry raw outputs for UI display
        "_raw_screen_text": screen_text,
        "_raw_audio_transcript": audio_transcript,
    }