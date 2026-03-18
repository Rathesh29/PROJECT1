import requests

TOKEN = "8702178619:AAE3wO-swCPHWrFYI1FuOJ5cidjESwzA2Jc"
CHAT_ID = "1214307350"

def send_telegram_notification(message: str):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message, "parse_mode": "Markdown"}
    
    response = requests.post(url, json=payload)
    print(f"Telegram Response: {response.json()}") # INDHA LINE-AH ADD PANNUNGA
    return response.json()