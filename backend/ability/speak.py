import pygame
import os
import edge_tts
import asyncio
import uuid
from pathlib import Path

# Cache the base directory
BASE_DIR = Path(__file__).parent.parent.parent

async def speak_text(text):
    print(f"Speaking: {text}")
    
    # Create audio dir if not exists
    audio_dir = BASE_DIR / "audio"
    audio_dir.mkdir(exist_ok=True)
    
    # Unique filename for concurrent speech support
    filename = f"speak_{uuid.uuid4().hex}.mp3"
    filepath = str(audio_dir / filename)

    try:
        communicate = edge_tts.Communicate(text, "en-US-ChristopherNeural")
        await communicate.save(filepath)

        pygame.mixer.init()
        pygame.mixer.music.load(filepath)
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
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

