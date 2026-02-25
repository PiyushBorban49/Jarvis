import pygame
import os
import edge_tts
import asyncio
import uuid
from pathlib import Path

# Cache the base directory
BASE_DIR = Path(__file__).parent.parent.parent

# ── Thread-safe speech lock ───────────────────────────────────────
# Ensures only one speech plays at a time; new speech interrupts old
_speech_lock = asyncio.Lock()
_current_speech_id = None


async def stop_speaking():
    """Stop any currently playing speech immediately."""
    global _current_speech_id
    _current_speech_id = None
    try:
        if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
            pygame.mixer.quit()
    except Exception:
        pass


async def speak_text(text: str):
    """
    Speak text aloud using edge-tts + pygame.
    If called while another speech is playing, the previous speech
    is interrupted and the new one starts immediately.
    """
    global _current_speech_id

    if not text or not text.strip():
        return

    # Assign a unique ID to this speech request
    speech_id = str(uuid.uuid4())
    _current_speech_id = speech_id

    # Stop any currently playing speech
    await stop_speaking()
    # Re-set our ID after stop (stop_speaking clears it)
    _current_speech_id = speech_id

    # Create audio dir if not exists
    audio_dir = BASE_DIR / "audio"
    audio_dir.mkdir(exist_ok=True)

    # Unique filename for concurrent speech support
    filename = f"speak_{speech_id}.mp3"
    filepath = str(audio_dir / filename)

    try:
        # Truncate very long responses for TTS (keep under ~500 chars)
        tts_text = text[:1500] if len(text) > 1500 else text

        communicate = edge_tts.Communicate(tts_text, "en-US-ChristopherNeural")
        await communicate.save(filepath)

        # Check if this speech is still the current one (not interrupted)
        if _current_speech_id != speech_id:
            return

        pygame.mixer.init()
        pygame.mixer.music.load(filepath)
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            # Check for interruption every 100ms
            if _current_speech_id != speech_id:
                pygame.mixer.music.stop()
                pygame.mixer.quit()
                return
            await asyncio.sleep(0.1)

        pygame.mixer.music.stop()
        pygame.mixer.quit()

    except Exception as e:
        print(f"Error in speak_text: {e}")
    finally:
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass
