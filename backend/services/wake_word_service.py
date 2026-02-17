"""
Enhanced wake word service with multiple keywords and voice profiles
"""
import pvporcupine
import pyaudio
import struct
import os
from typing import Callable, List, Dict
from utils.logging_config import logger

class EnhancedWakeWordDetector:
    def __init__(self):
        self.access_key = os.getenv("PORCUPINE_ACCESS_KEY", "")
        self.porcupine = None
        self.audio_stream = None
        self.is_listening = False
        self.callbacks: Dict[str, Callable] = {}
        
        # Available built-in keywords
        self.available_keywords = [
            "jarvis", "alexa", "computer", "hey google",
            "hey siri", "ok google", "picovoice"
        ]
        
        # User preferences
        self.active_keywords = ["jarvis", "computer"]
        self.sensitivity = 0.5  # 0.0 to 1.0
    
    def set_keywords(self, keywords: List[str]):
        """Set active wake words"""
        valid_keywords = [k for k in keywords if k in self.available_keywords]
        if valid_keywords:
            self.active_keywords = valid_keywords
            logger.info(f"Active wake words: {', '.join(valid_keywords)}")
        else:
            logger.warning("No valid keywords provided")
    
    def set_sensitivity(self, sensitivity: float):
        """Set detection sensitivity (0.0 - 1.0)"""
        self.sensitivity = max(0.0, min(1.0, sensitivity))
        logger.info(f"Wake word sensitivity: {self.sensitivity}")
    
    def register_callback(self, keyword: str, callback: Callable):
        """Register callback for specific keyword"""
        self.callbacks[keyword] = callback
    
    def start(self, default_callback: Callable = None):
        """Start listening for wake words"""
        if not self.access_key:
            logger.warning("Porcupine access key not set. Wake word detection disabled.")
            logger.info("Get your key at: https://console.picovoice.ai/")
            return
        
        try:
            # Initialize Porcupine with multiple keywords
            sensitivities = [self.sensitivity] * len(self.active_keywords)
            
            self.porcupine = pvporcupine.create(
                access_key=self.access_key,
                keywords=self.active_keywords,
                sensitivities=sensitivities
            )
            
            # Initialize PyAudio
            pa = pyaudio.PyAudio()
            self.audio_stream = pa.open(
                rate=self.porcupine.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=self.porcupine.frame_length
            )
            
            self.is_listening = True
            logger.info(f"🎤 Wake word detection started")
            logger.info(f"Active keywords: {', '.join(self.active_keywords)}")
            logger.info(f"Sensitivity: {self.sensitivity}")
            
            # Listen loop
            while self.is_listening:
                pcm = self.audio_stream.read(self.porcupine.frame_length)
                pcm = struct.unpack_from("h" * self.porcupine.frame_length, pcm)
                
                keyword_index = self.porcupine.process(pcm)
                
                if keyword_index >= 0:
                    detected_keyword = self.active_keywords[keyword_index]
                    logger.info(f"✅ Wake word detected: '{detected_keyword}'")
                    
                    # Call specific callback or default
                    if detected_keyword in self.callbacks:
                        self.callbacks[detected_keyword]()
                    elif default_callback:
                        default_callback(detected_keyword)
                    
        except Exception as e:
            logger.error(f"Wake word detection error: {e}")
        finally:
            self.stop()
    
    def stop(self):
        """Stop wake word detection"""
        self.is_listening = False
        
        if self.audio_stream:
            self.audio_stream.close()
        
        if self.porcupine:
            self.porcupine.delete()
        
        logger.info("Wake word detection stopped")
    
    def get_available_keywords(self) -> List[str]:
        """Get list of available keywords"""
        return self.available_keywords

# Singleton
enhanced_wake_word = EnhancedWakeWordDetector()
