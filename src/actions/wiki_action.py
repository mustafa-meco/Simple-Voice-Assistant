import wikipedia

def search_wikipedia(query):
    try:
        # Limit to 2 sentences for brevity in TTS
        summary = wikipedia.summary(query, sentences=2)
        return summary
    except wikipedia.DisambiguationError as e:
        return f"That search is too vague. Did you mean {e.options[0]}?"
    except wikipedia.PageError:
        return "I couldn't find a Wikipedia page for that."
    except Exception:
        return "I'm having trouble accessing Wikipedia."
