import sys
import threading
import itertools
import time
import logging
import psutil
import requests
import pyaudio
import ollama
import os
import contextlib
from ctypes import *
from typing import Any, Generator
from src.config import Config

# --- Colors ---
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_colored(text, color=Colors.ENDC):
    print(f"{color}{text}{Colors.ENDC}")

# --- Logger ---
def setup_logging():
    if Config.ENABLE_LOGGING:
        logging.basicConfig(
            filename=Config.LOG_FILE,
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

def log_info(msg):
    if Config.ENABLE_LOGGING:
        logging.info(msg)

# --- ALSA Error Suppression ---
ERROR_HANDLER_FUNC = CFUNCTYPE(None, c_char_p, c_int, c_char_p, c_int, c_char_p)

def py_error_handler(filename, line, function, err, fmt):
    """Dummy callback to swallow ALSA errors."""
    pass

c_error_handler = ERROR_HANDLER_FUNC(py_error_handler)

@contextlib.contextmanager
def no_alsa_error():
    try:
        asound = cdll.LoadLibrary('libasound.so')
        asound.snd_lib_error_set_handler(c_error_handler)
        yield
        asound.snd_lib_error_set_handler(None)
    except OSError:
        # Fallback if libasound not found or other ctypes error
        devnull = os.open(os.devnull, os.O_WRONLY)
        old_stderr = os.dup(2)
        sys.stderr.flush()
        os.dup2(devnull, 2)
        os.close(devnull)
        try:
            yield
        finally:
            os.dup2(old_stderr, 2)
            os.close(old_stderr)
    except Exception:
        # If all else fails, just yield
        yield

# --- Spinner ---
class Spinner:
    
    def __init__(self, message="Loading...", delay=0.1):
        self.spinner = itertools.cycle(['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏'])
        self.delay = delay
        self.busy = False
        self.spinner_visible = False
        self.message = message
        self._lock = threading.Lock()
        self.thread: Any = None

    def write_next(self):
        with self._lock:
            if not self.spinner_visible:
                sys.stdout.write(self.message + " ")
                self.spinner_visible = True
            sys.stdout.write(next(self.spinner))
            sys.stdout.flush()
            sys.stdout.write('\b')

    def run(self):
        with self._lock:
            self.spinner_visible = False
            
        sys.stdout.write(f"{Colors.CYAN}{self.message} {Colors.ENDC}")
        sys.stdout.flush()
        
        while self.busy:
            sys.stdout.write(next(self.spinner))
            sys.stdout.flush()
            time.sleep(self.delay)
            sys.stdout.write('\b')

    def start(self):
        self.busy = True
        self.thread = threading.Thread(target=self.run)
        self.thread.start()

    def stop(self):
        self.busy = False
        if self.thread:
            self.thread.join()
        sys.stdout.write('\r' + ' ' * (len(self.message) + 2) + '\r')
        sys.stdout.flush()

# --- Startup Checks ---
def check_requirements():
    print_colored("Running Startup Checks...", Colors.HEADER)
    all_passed = True
    
    # 1. Python Check
    if sys.version_info < (3, 11):
        print_colored(f"[FAIL] Python 3.11+ required. Found {sys.version.split()[0]}", Colors.FAIL)
        all_passed = False
    else:
        print_colored(f"[PASS] Python {sys.version.split()[0]}", Colors.GREEN)

    # 2. RAM Check
    try:
        ram = psutil.virtual_memory()
        total_gb = ram.total / (1024 ** 3)
        if total_gb < Config.REQUIRED_RAM_GB:
            print_colored(f"[WARN] Low RAM ({total_gb:.2f}GB). {Config.REQUIRED_RAM_GB}GB recommended.", Colors.WARNING)
        else:
            print_colored(f"[PASS] RAM Available: {total_gb:.2f}GB", Colors.GREEN)
    except ImportError:
         print_colored("[WARN] psutil not installed. Skipping RAM check.", Colors.WARNING)

    # 3. Ollama Connection
    try:
        requests.get(Config.OLLAMA_HOST, timeout=2)
        print_colored(f"[PASS] Ollama running at {Config.OLLAMA_HOST}", Colors.GREEN)
    except Exception:
        print_colored("[FAIL] Ollama not running. Run 'ollama serve'", Colors.FAIL)
        all_passed = False

    # 4. Model Check
    if all_passed: # Only check model if ollama is up
        try:
            models = ollama.list()
            # Handle ollama list response format
            if isinstance(models, dict) and 'models' in models:
                 model_names = [m['name'] for m in models['models']]
            else:
                 model_names = [] # Handle API change resilience
                 
            if any(Config.LLM_MODEL in m for m in model_names) or any("llama3.2" in m for m in model_names):
                 print_colored(f"[PASS] Model {Config.LLM_MODEL} found.", Colors.GREEN)
            else:
                 print_colored(f"[WARN] Model '{Config.LLM_MODEL}' not explicitly found. Pulling might be needed.", Colors.WARNING)
        except Exception as e:
            print_colored(f"[WARN] Could not verify models: {e}", Colors.WARNING)

    # 5. Microphone
    try:
        # Use our suppressor here too
        with no_alsa_error():
            p = pyaudio.PyAudio()
            info = p.get_host_api_info_by_index(0)
            numdevices = info.get('deviceCount') # type: ignore
            mics = 0
            for i in range(0, numdevices):
                if (p.get_device_info_by_host_api_device_index(0, i).get('maxInputChannels')) > 0: # type: ignore
                    mics += 1
            if mics > 0:
                print_colored(f"[PASS] Microphone detected ({mics} devices)", Colors.GREEN)
            else:
                print_colored("[FAIL] No microphone detected.", Colors.FAIL)
                all_passed = False
            p.terminate()
    except Exception as e:
        print_colored(f"[WARN] Audio system check partial failure: {e}", Colors.WARNING)
        # Don't fail hard on ALSA errors if devices might still work via default

    print("-" * 30)
    return all_passed
