import speech_recognition as sr
from typing import Optional

class VoiceInput:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = None
        
    def listen(self, timeout: int = 5, phrase_time_limit: int = 10) -> dict:
        """
        Listen for voice input and convert to text
        
        Args:
            timeout: Seconds to wait for speech to start
            phrase_time_limit: Maximum seconds for the phrase
        
        Returns:
            dict with 'text' or 'error'
        """
        try:
            # Initialize microphone if not already done
            if not self.microphone:
                self.microphone = sr.Microphone()
            
            with self.microphone as source:
                print("🎤 Listening...")
                # Adjust for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                # Listen for audio
                audio = self.recognizer.listen(
                    source, 
                    timeout=timeout, 
                    phrase_time_limit=phrase_time_limit
                )
                
                print("🔄 Processing...")
                
                # Convert speech to text using Google Speech Recognition
                text = self.recognizer.recognize_google(audio)
                
                return {
                    "status": "success",
                    "text": text
                }
                
        except sr.WaitTimeoutError:
            return {"error": "No speech detected within timeout period"}
        except sr.UnknownValueError:
            return {"error": "Could not understand audio"}
        except sr.RequestError as e:
            return {"error": f"Speech recognition service error: {e}"}
        except Exception as e:
            return {"error": str(e)}
    
    def listen_continuous(self, callback, stop_phrase: str = "stop listening"):
        """
        Continuously listen for voice commands
        
        Args:
            callback: Function to call with recognized text
            stop_phrase: Phrase to stop listening
        """
        print(f"🎤 Continuous listening started. Say '{stop_phrase}' to stop.")
        
        try:
            if not self.microphone:
                self.microphone = sr.Microphone()
            
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source)
                
                while True:
                    try:
                        audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=10)
                        text = self.recognizer.recognize_google(audio)
                        
                        print(f"📝 Heard: {text}")
                        
                        if stop_phrase.lower() in text.lower():
                            print("🛑 Stopping continuous listening")
                            break
                        
                        callback(text)
                        
                    except sr.WaitTimeoutError:
                        continue
                    except sr.UnknownValueError:
                        continue
                        
        except KeyboardInterrupt:
            print("\n🛑 Stopped by user")
        except Exception as e:
            print(f"Error in continuous listening: {e}")

# Singleton
voice_input = VoiceInput()
