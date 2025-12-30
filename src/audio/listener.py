from typing import Dict, Any, Optional
import speech_recognition as sr
from src.stt.google_stt import GoogleSTT
from src.stt.vosk_stt import VoskSTT
from src.config import Config

class VoiceListener:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.google_stt = GoogleSTT()
        self.vosk_stt = VoskSTT()
        self.calibrate()

    def calibrate(self):
        try:
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
        except Exception as e:
            print(f"Calibration failed: {e}")

    def listen(self):
        try:
            with self.microphone as source:
                # print("Listening...") # Handled by UI
                audio = self.recognizer.listen(source, timeout=Config.STT_TIMEOUT, phrase_time_limit=Config.STT_PHRASE_LIMIT)

            # 1. Try Google STT (Online High Accuracy)
            try:
                text, confidence = self.google_stt.recognize(audio)
                if text:
                    return {'success': True, 'text': text, 'confidence': confidence}
                else:
                    return {'success': False, 'text': None, 'confidence': 0.0}
            except Exception:
                # 2. Fallback to Vosk/Offline STT
                try:
                    text = self.vosk_stt.recognize(audio)
                    if text:
                        return {'success': True, 'text': text, 'confidence': 0.7} # Estimate confidence for offline
                    else:
                        return {'success': False, 'text': None, 'confidence': 0.0}
                except Exception as offline_err:
                    print(f"Offline STT failed: {offline_err}")
                    return {'success': False, 'text': None, 'confidence': 0.0}

        except sr.WaitTimeoutError:
            return {'success': False, 'text': None, 'confidence': 0.0}
        except Exception as e:
            print(f"Listener Error: {e}")
            return {'success': False, 'error': str(e), 'confidence': 0.0}
