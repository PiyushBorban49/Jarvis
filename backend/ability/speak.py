import pygame
import os
import edge_tts
import asyncio

async def speak_text(text):
    print(f"Speaking: {text}")
    async def speak(text):
        communicate = edge_tts.Communicate(text, "en-US-ChristopherNeural")
        await communicate.save("response.mp3")

    await speak(text)

    pygame.mixer.init()
    pygame.mixer.music.load(r"D:\python\Projects\LangGraph\Jarvis\response.mp3")
    pygame.mixer.music.play()

    while pygame.mixer.music.get_busy():
        await asyncio.sleep(0.1)

    pygame.mixer.music.stop()
    pygame.mixer.quit()
    if os.path.exists(r"D:\python\Projects\LangGraph\Jarvis\response.mp3"):
        os.remove(r"D:\python\Projects\LangGraph\Jarvis\response.mp3")

