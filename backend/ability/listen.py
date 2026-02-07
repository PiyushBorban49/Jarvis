import speech_recognition as sr
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
client = Groq(api_key=GROQ_API_KEY)

def listen_from_microphone(timeout=5, phrase_time_limit=10):
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Adjusting for ambient noise...")
        r.adjust_for_ambient_noise(source)
        print("Listening...")
        try:
            audio = r.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
        except sr.WaitTimeoutError:
            print("Listening timed out.")
            return ""

    try:
        print("Recognizing with Groq...")
        # Save audio to a temporary file
        with open("temp_audio.wav", "wb") as f:
            f.write(audio.get_wav_data())
        
        with open("temp_audio.wav", "rb") as file:
            transcription = client.audio.transcriptions.create(
                file=("temp_audio.wav", file.read()),
                model="whisper-large-v3-turbo",
                response_format="text"
            )
        
        text = transcription
        print(f"Recognized Text: {text}")
        
        # Cleanup
        if os.path.exists("temp_audio.wav"):
            os.remove("temp_audio.wav")
            
        return text
    except Exception as e:
        print(f"STT Error: {e}")
        return ""
