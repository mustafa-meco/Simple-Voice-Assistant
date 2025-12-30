import os
import json
import speech_recognition as sr

class VoskSTT:
    def __init__(self, model_path="model"):
        self.model_path = model_path
        self.recognizer = sr.Recognizer()
        if not os.path.exists(model_path) and model_path != "model":
             print(f"Warning: Vosk model not found at {model_path}")

    def recognize(self, audio):
        try:
            val_json = self.recognizer.recognize_vosk(audio)
            
            try:
                data = json.loads(val_json)
                return data.get('text', '')
            except json.JSONDecodeError:
                return None
                
        except sr.UnknownValueError:
            return None
        except sr.RequestError as e:
             raise Exception(f"Offline Recognition Error: {e}")
