from datetime import datetime

def get_time():
    now = datetime.now()
    return f"It's {now.strftime('%l:%M %p').strip()}."
