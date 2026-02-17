"""
Multi-language support
"""
from langdetect import detect
from googletrans import Translator
from utils.logging_config import logger
from utils.error_handling import safe_execute

class MultiLanguageService:
    def __init__(self):
        self.translator = Translator()
        self.supported_languages = {
            'en': 'English',
            'es': 'Spanish',
            'fr': 'French',
            'de': 'German',
            'hi': 'Hindi',
            'zh-cn': 'Chinese',
            'ja': 'Japanese',
            'ar': 'Arabic'
        }
    
    @safe_execute(default_return='en')
    def detect_language(self, text: str) -> str:
        """Detect language of text"""
        try:
            lang = detect(text)
            logger.info(f"Detected language: {lang}")
            return lang
        except:
            return 'en'  # Default to English
    
    @safe_execute(default_return=None)
    def translate(self, text: str, target_lang: str, source_lang: str = 'auto') -> str:
        """Translate text to target language"""
        try:
            result = self.translator.translate(
                text,
                src=source_lang,
                dest=target_lang
            )
            return result.text
        except Exception as e:
            logger.error(f"Translation error: {e}")
            return text  # Return original if translation fails
    
    def process_multilingual_query(self, query: str) -> dict:
        """Process query in any language"""
        # Detect language
        detected_lang = self.detect_language(query)
        
        # Translate to English for processing
        if detected_lang != 'en':
            english_query = self.translate(query, 'en', detected_lang)
        else:
            english_query = query
        
        return {
            "original_query": query,
            "detected_language": detected_lang,
            "english_query": english_query
        }
    
    def localize_response(self, response: str, target_lang: str) -> str:
        """Translate response back to user's language"""
        if target_lang == 'en':
            return response
        
        return self.translate(response, target_lang, 'en')

# Singleton
multilang_service = MultiLanguageService()
