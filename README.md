# R&D Local Voice Agent


## 1. High-Level Architecture 

### Core Components
*   **Audio Input**: Captured via PyAudio and act as the ears of the system.
*   **Speech-to-Text (STT)**: A hybrid approach using Google STT (Online/Free Tier) for high accuracy, automatically falling back to Vosk (Offline) for privacy and reliability.
*   **Logic Layer (Brain)**:
    *   **Intent Parser**: Regex-based router for zero-latency handling of specific commands (Time, Weather, System).
    *   **Reasoning Engine**: Ollama running Llama 3.2 for complex queries and chat.
*   **Text-to-Speech (TTS)**: pyttsx3, an offline, operating-system native engine for instant, zero-cost speech synthesis.
*   **Session Handling**: A ConversationManager maintains a sliding window of recent turns to provide context to the LLM.

### Architecture Diagram

```mermaid
graph TD
    User((User)) -->|Voice| Mic[Microphone]
    Mic -->|Audio Stream| Listener[VoiceListener]
    
    subgraph "Perception"
        Listener -->|Primary| Google[Google STT]
        Listener -->|Fallback| Vosk[Vosk Offline]
    end
    
    subgraph "Logic & Reasoning"
        Google & Vosk -->|Text transcribe| Parser{Intent Parser}
        Parser -->|Cmd Match| Router[Command Router]
        Parser -->|No Match| Context[Conversation Context]
        Context -->|History+Prompt| LLM[Ollama / Llama 3.2]
    end
    
    subgraph "Execution"
        Router -->|Execute| Actions[Weather/Time Utils]
        Actions & LLM -->|Response Text| TTS[pyttsx3 Synthesizer]
    end
    
    TTS -->|Audio| Speaker[Speaker Output]
    Speaker -->|Sound| User
```

### Data Flow & Latency Breakdown
1.  **VAD (Voice Activity Detection)**: The Listener waits for silence (~0.5s pause) to determine end-of-speech.
2.  **STT Processing**: Audio is sent to Google (~1.5s latency). If network fails, Vosk processes locally (~0.8s on CPU).
3.  **Routing**: IntentParser classifies text in under 10 ms.
4.  **Generation**:
    *   *Simple Command*: Deterministic logic returns instantly (0ms).
    *   *LLM Query*: Llama 3.2 (1B) generates response in ~0.8s (Time-To-First-Token).
5.  **Synthesis (TTS)**: pyttsx3 initializes and begins stream in ~0.2s.

**Total Latency**: ~2.5s to 4.5s (Typical). The primary bottleneck is the Network I/O for STT.

---

## 2. Technical Understanding (PDF 4.2)

### 1. Latency
**Why does latency matter?** 
In human conversation, turn-taking happens in milliseconds. If an agent takes more than 1 second to respond, it breaks the feeling of real presence.
**What makes it slow?** 
First uploading audio to the cloud, then loading heavy AI models into RAM, and finally waiting for full sentences before processing.

### 2. Conversation State
**What does "remembering context" mean?** 
It means persisting a history of "User said X, Agent said Y" and feeding this window back into the model for the next turn.
**Example**: 
User: "My Name is Mustafa, I am 24 years old." -> Agent: "Hello Mustafa! It's nice to meet you." -> User: "How old am I?" 
*Without memory, the agent would ask "Who is you?". With memory, it resolves 'you' to Mustafa.*

### 3. Errors
**What happens if STT is wrong?** 
It making a cascade effect or domino effect where the error is carried to the intent parser resulting in wrong intent then either the agent will fail to perform the action or perform the wrong action and results with non-sense output.
**How to respond?** 
Fail gracefully. Instead of guessing or staying silent, the agent should say "I didn't quite catch that, could you repeat?" to reset the interaction.

### 4. Fallback
**What to say when confused?** 
"I'm not sure how to help with that, but I can check the time or search Wikipedia.", a message that combines both the agent's inability to perform the action and the agent's ability to perform the action. 
OR
"I didn't quite catch that. Could you repeat?" to reset the interaction.
**Why is this important?** 
It manages user expectations. It prevents frustration by clearly defining the boundaries of what the agent *can* do, rather than leaving the user guessing.

---

## 3. Research & Evaluation 

### Component Comparison Matrix

| Layer | Option A (Implemented) | Option B (Typical Paid Stack) | Trade-off Analysis |
|:---|:---|:---|:---|
| **STT** | **Google (Free) + Vosk** | **Deepgram Nova-2** | **Cost vs Speed**: Google is free but slow (~1.5s). Deepgram is instant (<300ms) but costs $0.0043/min. <br>**Privacy**: Vosk runs locally; Deepgram sends audio to cloud. |
| **TTS** | **pyttsx3 (System)** | **ElevenLabs** | **Quality vs Latency**: pyttsx3 is instant & free but robotic. ElevenLabs is human-like but adds ~400ms lag and costs $50/1M chars. |
| **Reasoning** | **Local Llama 3.2** | **GPT-4o API** | **Smarts vs Lock-in**: Llama 1B is "dumber" but private/free. GPT-4o is brilliant but creates vendor lock-in and costs money per prompt. |
| **Streaming** | **Request/Response** | **WebSockets** | **Simplicity vs UX**: R/R is easy to debug. WebSockets enable "interruptibility" and lower real-time latency but strictly require complex async infra. |

### Cost Breakdown (Bonus)
**Scenario**: 1,000 minutes of conversation.

*   **Our Stack Cost**: **$0.00**
*   **Paid Stack Cost**: **~$21.35** (STT $4.30 + LLM $1.25 + TTS $15.00 + Hosting $0.80)

---

## 4. R&D Thinking Questions

1.  **Why is Voice harder than Text?**
    Voice agents deal with continuous analog signals rather than discrete, error-corrected text. This leads to two main difficulties:
    *  **Latency Sensitivity**: While text users tolerate a "typing" indicator for seconds, voice users perceive silence longer than 500–800ms as a broken interaction based on researches.
    * **Error Propagation**:  A single misheard word in the Speech-to-Text (STT) layer cascades down, corrupting the intent parsing and Large Language Model (LLM) layers.
2.  **Why is Interruption hard?**
    The microphone hears the speaker's output. So the agent hears itself speaking and thinks the user is talking, creating an infinite feedback loop. This could be solved with Acoustic Echo Cancellation (AEC).
3.  **Challenges with Arabic vs English?**
    There is a significant split between written Modern Standard Arabic (MSA) and various spoken dialects (e.g., Egyptian or Gulf), meaning models trained on formal text often fail on casual speech. Also the Diacritization (Tashkeel), Because vowels are often omitted in writing, the same set of letters can have multiple meanings, making both Text-to-Speech (TTS) generation and intent extraction highly context-dependent. As well as Arabic is an agglutinative language where one complex word can represent an entire English sentence, leading to higher rates of "Out-Of-Vocabulary" errors for STT models.
4.  **How do you know an agent is "Good"?**
    *   **Latency (Time-To-First-Byte)**: A response within less than 1.0 second is considered natural and excellent.
    *   **Task Completion Rate (TCR)**: This measures the percentage of interactions where the user achieves their goal without needing to repeat themselves.
    *   **False Wakes**: Does it ignore background noise?
    *   **Voice Quality**: natural vs robotic



---

## 5. Installation & Usage

### Prerequisites
*   **Python 3.11+**
*   **Ollama Models**: `ollama pull llama3.2:1b`
*   **System Dependencies** (Linux): `sudo apt install python3-pyaudio portaudio19-dev`

### Setup
```bash
git clone <repo>
cd voice-agent
pip install -r requirements.txt

# Download and Setup Vosk Model (Small EN)
mkdir -p model
wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip -O model.zip
unzip model.zip
mv vosk-model-small-en-us-0.15/* model/
rm -rf vosk-model-small-en-us-0.15 model.zip

python main.py
```

### Usage
*   **Start**: Run the script. Wait for "System Ready".
*   **Commands**:
    *   "What time is it?" -> Local Action.
    *   "Search Wikipedia for [Topic]" -> API Action.
    *   "Why is the sky blue?" -> LLM Query.
    *   "Show stats" -> View session metrics.
*   **Stop**: Say "Exit" or `Ctrl+C`.

---

## 6. Bonus Points
*   **Observability**: Real-time logging to `voice_agent.log` and voice-accessible `/stats` command.
*   **Security**: Fully local execution option (Vosk + Ollama) ensures data sovereignty.
*   **Cost**: Analyzed and optimized to zero.
