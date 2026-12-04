from flask import Flask, jsonify
import requests
import time
import threading

app = Flask(__name__)

# Configurações
EVOLUTION_API_URL = "https://pool-evolution-api-001.cloud.pageup.dev.br"
API_KEY = "c31cdb2d4e5ab4751342ca31e7debeb2"
INSTANCE = "WhatsSilInfo"

def get_messages():
    url = f"{EVOLUTION_API_URL}/chat/findMessages/{INSTANCE}"
    headers = {"apikey": API_KEY, "Content-Type": "application/json"}
    data = {"where": {"key.fromMe": False}}
    try:
        response = requests.post(url, json=data, headers=headers)
        if response.status_code == 200:
            return response.json().get("messages", [])
    except:
        pass
    return []

def send_message(number, text):
    url = f"{EVOLUTION_API_URL}/message/sendText/{INSTANCE}"
    headers = {"apikey": API_KEY, "Content-Type": "application/json"}
    data = {"number": number, "text": text}
    try:
        requests.post(url, json=data, headers=headers)
    except:
        pass

def responder(msg_text, number):
    texto = msg_text.lower().strip()
    if texto in ["oi", "olá", "ola", "oie"]:
        send_message(number, "Olá! Bem-vindo à Sil Informática!\n\nDigite:\n1 - Suporte técnico\n2 - Orçamento\n3 - Horários\n4 - Endereço")
    elif texto == "1":
        send_message(number, "🔧 Suporte Técnico\n\nDescreva o problema do seu equipamento.")
    elif texto == "2":
        send_message(number, "💰 Orçamento\n\nEnvie fotos e descrição do equipamento.")
    elif texto == "3":
        send_message(number, "🕐 Horários:\nSeg a Sex: 8h às 18h\nSáb: 8h às 12h")
    elif texto == "4":
        send_message(number, "📍 Endereço:\nRua Exemplo, 123 - Centro")

def monitorar():
    vistos = set()
    while True:
        try:
            msgs = get_messages()
            for msg in msgs:
                msg_id = msg.get("key", {}).get("id", "")
                if msg_id in vistos:
                    continue
                if not msg.get("key", {}).get("fromMe"):
                    vistos.add(msg_id)
                    number = msg.get("key", {}).get("remoteJid", "").split("@")[0]
                    text = msg.get("message", {}).get("conversation", "")
                    if text:
                        responder(text, number)
        except:
            pass
        time.sleep(5)

@app.route('/')
def index():
    return "Bot Sil Informática - Online"

@app.route('/webhook', methods=['GET', 'POST'])
def webhook():
    return jsonify({"status": "ok"}), 200

if __name__ == '__main__':
    t = threading.Thread(target=monitorar, daemon=True)
    t.start()
    app.run(host='0.0.0.0', port=8080)
