import time
import datetime
from typing import Dict, Any, List
from src.config import Config
from src.utils import Colors, print_colored, Spinner, check_requirements, setup_logging, log_info, no_alsa_error
from src.audio.listener import VoiceListener
from src.audio.speaker import VoiceSynthesizer
from src.brain.intent_parser import IntentParser
from src.brain.conversation import ConversationManager
from src.brain.ollama_client import OllamaClient
import src.actions.time_action as time_action
import src.actions.weather_action as weather_action
import src.actions.wiki_action as wiki_action

# Session Statistics Tracking
STATS = {
    "start_time": time.time(),
    "turns": 0,
    "errors": 0,
    "avg_latency": 0.0,
    "latencies": []
}

def print_help():
    print_colored("\n--- Available Voice Commands ---", Colors.HEADER)
    print(f"{Colors.GREEN}'What time is it?'{Colors.ENDC}       - Time")
    print(f"{Colors.GREEN}'Weather in [City]'{Colors.ENDC}      - Weather")
    print(f"{Colors.GREEN}'Search Wikipedia for...'{Colors.ENDC} - Knowledge")
    print(f"{Colors.GREEN}'What can you do?'{Colors.ENDC}        - Show this menu")
    print(f"{Colors.GREEN}'Show stats'{Colors.ENDC}              - Session Info")
    print(f"{Colors.GREEN}'Clear memory'{Colors.ENDC}            - Reset Chat")
    print(f"{Colors.GREEN}'Exit'{Colors.ENDC}                    - Shutdown")
    print("--------------------------------\n")

def print_stats():
    duration = time.time() - STATS["start_time"]
    avg = sum(STATS["latencies"]) / len(STATS["latencies"]) if STATS["latencies"] else 0
    print_colored("\n--- Session Statistics ---", Colors.HEADER)
    print(f"Duration: {str(datetime.timedelta(seconds=int(duration)))}")
    print(f"Turns:    {STATS['turns']}")
    print(f"Errors:   {STATS['errors']}")
    print(f"Avg Latency: {avg:.2f}s")
    print("--------------------------\n")

def save_summary():
    log_info("Session ended.")
    with open("session_summary.txt", "w") as f:
        f.write(f"Session Date: {datetime.datetime.now()}\n")
        f.write(f"Total Turns: {STATS['turns']}\n")

def main():
    setup_logging()
    
    # 1. Startup Checks
    # Wrap checks in ALSA suppression since check_requirements calls PyAudio
    with no_alsa_error():
        if not check_requirements():
            print_colored("Startup checks failed. Fix issues above and restart.", Colors.FAIL)
            return

    print_colored("\n🤖 Initializing Voice Agent...", Colors.HEADER)
    
    try:
        # Initialize Components
        spinner = Spinner("Loading modules...")
        spinner.start()
        
        # Suppress PyAudio init noise in Listener
        with no_alsa_error():
            speaker = VoiceSynthesizer()
            listener = VoiceListener()
            parser = IntentParser()
            conversation = ConversationManager()
            llm = OllamaClient()
        
        spinner.stop()
        
        speaker.speak("System ready. How can I help you?")
        print_colored("✔ System Ready!", Colors.GREEN)
        print_help()
        
    except Exception as e:
        print_colored(f"Critical Init Error: {e}", Colors.FAIL)
        return

    # Main Loop
    while True:
        try:
            # 2. Listen
            print_colored("\n🎤 Listening...", Colors.CYAN)
            intent_start = time.time()
            
            # Listen blocks
            # Also suppress ALSA errors during listening (stream open/close)
            with no_alsa_error():
                result = listener.listen()
            
            if not result['success']:
                if result.get('error'):
                    # Only print legitimate python errors, not noise
                    print_colored(f"⚠ Listener Error: {result['error']}", Colors.WARNING)
                    STATS['errors'] += 1
                continue # Silent loop if no speech detected

            user_text = result['text']
            confidence = result.get('confidence', 0.0)
            
            # Confidence Check
            if confidence < Config.MIN_CONFIDENCE and len(user_text) > 3:
                print_colored(f"Low confidence ({confidence:.2f}). Asking to repeat.", Colors.WARNING)
                speaker.speak("I didn't quite catch that. Could you repeat?")
                continue

            print(f"{Colors.BLUE}>> User: {user_text} {Colors.ENDC}")
            log_info(f"User: {user_text}")
            
            # 3. Intent & Action
            STATS['turns'] += 1
            spin_think = Spinner("🤔 Thinking...")
            spin_think.start()
            
            parsed = parser.parse(user_text)
            intent = parsed['intent']
            entities = parsed['entities']
            
            response_text = ""
            
            # --- Routing Logic ---
            if intent == 'exit':
                spin_think.stop()
                speaker.speak("Goodbye!")
                break
                
            elif intent == 'system_help':
                spin_think.stop()
                print_help()
                speaker.speak("Here are the commands I understand.")
                # Don't speak response_text, loop back
                continue 

            elif intent == 'system_stats':
                spin_think.stop()
                print_stats()
                speaker.speak("I've displayed the session statistics.")
                continue

            elif intent == 'system_clear':
                conversation.clear()
                spin_think.stop()
                print_colored("Memory cleared.", Colors.GREEN)
                speaker.speak("Conversation memory has been cleared.")
                continue

            elif intent == 'system_config':
                spin_think.stop()
                print(Config)
                speaker.speak("Configuration displayed.")
                continue

            elif intent == 'get_time':
                response_text = time_action.get_time()
                
            elif intent == 'get_weather':
                response_text = weather_action.get_weather(entities.get('city', 'Cairo'))
                
            elif intent == 'search_wiki':
                response_text = wiki_action.search_wikipedia(entities.get('query', ''))
                
            else: # Chat
                # Add context
                conversation.add_turn('user', user_text)
                response_text = llm.generate(user_text, conversation.get_context())
                conversation.add_turn('assistant', response_text)

            spin_think.stop()
            
            # Timestamp for latency metrics
            process_time = time.time() - intent_start
            STATS['latencies'].append(process_time)

            # 4. Speak
            if response_text:
                log_info(f"Agent: {response_text}")
                print(f"{Colors.GREEN}>> Agent: {response_text}{Colors.ENDC}")
                
                print_colored(f"🔊 Speaking... ({process_time:.2f}s latency)", Colors.WARNING)
                speaker.speak(response_text)
            
        except KeyboardInterrupt:
            print_colored("\n🛑 Stopping...", Colors.FAIL)
            break
        except Exception as e:
            print_colored(f"Runtime Error: {e}", Colors.FAIL)
            STATS['errors'] += 1
            log_info(f"Error: {e}")

    # Shutdown
    save_summary()
    print_stats()
    print_colored("Thank you for testing the Voice Agent!", Colors.HEADER)

if __name__ == "__main__":
    main()
