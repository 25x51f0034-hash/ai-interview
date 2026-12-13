import io
import wave

from google.genai import types
from modules.ai_engine import ask_ai  # reuses your retry logic


def transcribe_audio(audio_file):
    """Turns a recorded answer into text. Returns (text, duration_in_seconds)."""
    audio_bytes = audio_file.getvalue()

    # Work out how long the recording is (the recorder gives a WAV file)
    with wave.open(io.BytesIO(audio_bytes), "rb") as w:
        duration = w.getnframes() / float(w.getframerate())

    prompt = (
        "Transcribe this audio exactly as spoken. Include filler words such as "
        "um, uh, like and basically. Output only the transcript."
    )
    text = ask_ai([types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"), prompt])
    return text.strip(), duration


def words_per_minute(text, duration):
    """Speaking pace. Around 110-160 is comfortable in an interview."""
    if duration < 1:
        return 0
    return round(len(text.split()) / (duration / 60))


def pace_tip(wpm):
    if wpm == 0:
        return ""
    if wpm < 100:
        return f"Pace: {wpm} words/min. A bit slow. Try to sound more energetic."
    if wpm > 170:
        return f"Pace: {wpm} words/min. Too fast. Slow down and pause between ideas."
    return f"Pace: {wpm} words/min. Good, natural speed."