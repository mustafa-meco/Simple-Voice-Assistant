from typing import Optional, List, Any
import pyttsx3
from src.config import Config

class VoiceSynthesizer:
    
    def __init__(self):
        self.engine = pyttsx3.init()
        self.setup_voice()

    def setup_voice(self):
        self.engine.setProperty('rate', Config.TTS_RATE)
        self.engine.setProperty('volume', Config.TTS_VOLUME)
        self.set_voice('english', 'male')

    def list_voices(self):
        return self.engine.getProperty('voices')

    def set_voice(self, language= 'english', gender= 'male'):
        voices = self.list_voices()
        for voice in voices:
            name = voice.name.lower()
            if language in name and gender in name:
                self.engine.setProperty('voice', voice.id)
                return
        # Fallback to just english
        for voice in voices:
             if 'english' in voice.name.lower():
                  self.engine.setProperty('voice', voice.id)
                  return

    def speak(self, text):
        if not text:
            return
            
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            print(f"TTS Error: {e}")
            pass
