from dataclasses import dataclass

@dataclass
class Config:
    
    # Model Settings
    LLM_MODEL = "llama3.2:latest"
    OLLAMA_HOST = "http://localhost:11434"
    
    # Audio Settings
    TTS_RATE = 170
    TTS_VOLUME = 1.0
    
    # STT Settings
    STT_TIMEOUT = 5
    STT_PHRASE_LIMIT = 10
    MIN_CONFIDENCE = 0.7  # Threshold for asking to repeat (0.0-1.0)
    
    # Conversation Settings
    MAX_HISTORY_TURNS = 10
    
    # Features
    ENABLE_PERFERENCE_LOGGING = True
    ENABLE_LOGGING = True
    LOG_FILE = "voice_agent.log"
    
    # System Requirements
    REQUIRED_RAM_GB = 4  # Minimal check for warning
