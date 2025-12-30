from typing import List, Dict
from src.config import Config

class ConversationManager:
    
    def __init__(self):
        self.history = []
        
    def add_turn(self, role, content):
        self.history.append({'role': role, 'content': content})
        # Prune to keep within MAX_HISTORY_TURNS
        if len(self.history) > Config.MAX_HISTORY_TURNS * 2:
            self.history = self.history[-(Config.MAX_HISTORY_TURNS * 2):]
            
    def get_context(self):
        return self.history

    def clear(self):
        self.history = []
