"""
Input Layer
Phase 1: Accepts pasted project description + opening explanation as text.
Phase 2 stubs: OCR from screen capture, STT from microphone audio.
"""


def process_inputs(project_description: str, opening_explanation: str) -> dict:
    """
    Cleans and structures raw inputs into a context object
    consumed by all downstream layers.
    """
    context = {
        "project_description": project_description.strip(),
        "opening_explanation": opening_explanation.strip(),
    }
    return context


# TODO: PHASE 2 - Replace project_description input with this
def capture_screen_ocr() -> str:
    """
    Captures current screen and extracts text via OCR.
    Returns extracted text string.
    Libraries to use: Pillow for screenshot, pytesseract for OCR.
    """
    raise NotImplementedError("Phase 2: OCR screen capture not yet implemented.")


# TODO: PHASE 2 - Replace opening_explanation input with this
def transcribe_opening_audio() -> str:
    """
    Records student's opening explanation via microphone.
    Sends audio to Groq Whisper STT API.
    Returns transcribed text string.
    """
    raise NotImplementedError("Phase 2: Audio transcription not yet implemented.")
