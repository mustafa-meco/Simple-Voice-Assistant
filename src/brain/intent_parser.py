import re
from typing import Dict, Any

class IntentParser:
    def __init__(self):
        pass

    def parse(self, text):
        text = text.lower().strip()
        result = {'intent': 'unknown', 'entities': {}, 'confidence': 0.0}
        
        # --- System Intents ---
        # Help
        if any(x in text for x in ["what can you do", "help menu", "show help", "list commands"]):
             result['intent'] = 'system_help'
             result['confidence'] = 0.95
             return result
             
        # Stats
        if any(x in text for x in ["show stats", "show statistics", "session info", "how long have we been talking"]):
             result['intent'] = 'system_stats'
             result['confidence'] = 0.95
             return result
             
        # Clear Memory
        if any(x in text for x in ["clear memory", "clear history", "reset chat", "forget everything"]):
             result['intent'] = 'system_clear'
             result['confidence'] = 0.95
             return result
             
        # Config (Rare, but kept)
        if any(x in text for x in ["show config", "show settings", "current configuration"]):
             result['intent'] = 'system_config'
             result['confidence'] = 0.95
             return result

        # --- Core Intents ---
        
        # Time Intent
        if re.search(r"\b(time|clock)\b", text) and re.search(r"\b(what|tell|current)\b", text):
            result['intent'] = 'get_time'
            result['confidence'] = 0.95
            return result
            
        # Weather Intent
        if "weather" in text:
            result['intent'] = 'get_weather'
            result['confidence'] = 0.9
            match = re.search(r"weather in ([\w\s]+)", text)
            if match:
                result['entities']['city'] = match.group(1).strip()
            else:
                result['entities']['city'] = 'Cairo'
            return result
            
        # Wikipedia Intent
        wiki_match = re.search(r"\b(who is|what is|search wikipedia for|search for|tell me about)\s+(.*)", text)
        if "wikipedia" in text or (wiki_match and len(text.split()) < 8):
            result['intent'] = 'search_wiki'
            result['confidence'] = 0.8
            
            if wiki_match:
                 query = wiki_match.group(2)
            else:
                 query = text
                 
            # Cleanup common phrases
            query = query.replace("wikipedia", "").replace("search for", "").strip()
            result['entities']['query'] = query
            return result
            
        # Exit Intent
        if text in ["exit", "quit", "stop", "goodbye", "bye", "shutdown"]:
             result['intent'] = 'exit'
             result['confidence'] = 1.0
             return result

        # Chat Fallback
        result['intent'] = 'chat'
        result['confidence'] = 0.5
        return result
