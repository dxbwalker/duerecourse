"""ElevenLabs voice readout — STRETCH GOAL.

Only ship if the H+3:15 timecheck has slack. Unlocks the separately
judged "Best Use of ElevenLabs" bonus prize.

Usage:
    from src.voice import speak
    speak("Letter text...")

Requires:
    - ELEVENLABS_API_KEY in .env
    - ELEVENLABS_VOICE_ID in .env (pick one from your account)
    - `uv pip install elevenlabs` (already in [voice] extras)
"""

from __future__ import annotations

from src.config import Config


def speak(text: str) -> None:
    """Synthesize the text through ElevenLabs and play it locally."""
    from elevenlabs.client import ElevenLabs  # type: ignore
    from elevenlabs import play  # type: ignore

    cfg = Config.load()
    if not cfg.elevenlabs_api_key or not cfg.elevenlabs_voice_id:
        raise RuntimeError(
            "ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID must be set."
        )

    client = ElevenLabs(api_key=cfg.elevenlabs_api_key)
    audio = client.text_to_speech.convert(
        voice_id=cfg.elevenlabs_voice_id,
        model_id="eleven_turbo_v2_5",
        text=text,
        output_format="mp3_44100_128",
    )
    play(audio)
