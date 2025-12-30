import requests

def get_weather(city):
    try:
        # format=%C+%t uses wttr.in's Condition + Temp formatting
        url = f"https://wttr.in/{city}?format=%C+%t"
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            return f"The weather in {city} is {response.text.strip()}."
        else:
            return "I couldn't get the weather data right now."
    except Exception:
        return "I'm having trouble forcing an internet connection."
