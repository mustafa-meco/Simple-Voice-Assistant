import speech_recognition as sr
from src.config import Config

class GoogleSTT:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.daily_usage = 0
        self.DAILY_LIMIT = 50

    def recognize(self, audio):
        if self.daily_usage >= self.DAILY_LIMIT:
            print("Warning: Google STT daily limit reached.")
            raise Exception("Daily limit reached")
            
        try:
            result = self.recognizer.recognize_google(audio, show_all=True)
            self.daily_usage += 1
            
            if not result or 'alternative' not in result:
                return None, 0.0
                
            best = result['alternative'][0]
            text = best.get('transcript', '')
            confidence = best.get('confidence', 0.8) # Default to 0.8 if not provided
            
            return text, confidence
            
        except sr.UnknownValueError:
            return None, 0.0
        except sr.RequestError as e:
            raise Exception(f"Google API Error: {e}")
