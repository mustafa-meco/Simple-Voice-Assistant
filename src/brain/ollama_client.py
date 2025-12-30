from typing import List, Dict, Any
import requests
import ollama
from src.config import Config

class OllamaClient:
    def __init__(self):
        self.host = Config.OLLAMA_HOST
        self.model = Config.LLM_MODEL

    def is_available(self):
        try:
            response = requests.get(self.host)
            return response.status_code == 200
        except Exception:
            return False

    def generate(self, user_input, context = []):
        messages = context.copy()
        try:
            print(f"Querying LLM ({self.model})...")
            response = ollama.chat(model=self.model, messages=messages)
            return response['message']['content']
        except Exception as e:
            print(f"Ollama Error: {e}")
            return "I'm having trouble thinking right now. Is my brain (Ollama) turned on?"
