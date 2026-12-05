from flask import Flask, jsonify, request
import requests

app = Flask(__name__)

EVOLUTION_API_URL = "https://pool-evolution-api-001.cloud.pageup.dev.br"
API_KEY = "c31cdb2d4e5ab4751342ca31e7debeb2"
INSTANCE = "WhatsSilInfo"

def send_message(number, text):
    url = f"{EVOLUTION_API_URL}/message/sendText/{INSTANCE}"
    headers = {"apikey": API_KEY, "Content-Type": "application/json"}
    data = {"number": number, "text": text}
    try:
        response = requests.post(url, json=data, headers=headers, timeout=10)
        print(f"[ENVIO] {number}: {response.status_code}")
    except Exception as e:
        print(f"[ENVIO ERRO] {e}")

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

@app.route('/')
def index():
    return "Bot Sil Informática - Online"

@app.route('/testar-api')
def testar_api():
    # Testa o endpoint correto da Evolution API v2
    url = f"{EVOLUTION_API_URL}/chat/findMessages/{INSTANCE}"
    headers = {"apikey": API_KEY, "Content-Type": "application/json"}
    # Número da esposa (baseado no print anterior)
    data = {
        "where": {
            "key.remoteJid": "555195188818@s.whatsapp.net"
        },
        "limit": 10
    }
    try:
        response = requests.post(url, json=data, headers=headers, timeout=10)
        return f"<h1>Resultado da API:</h1><pre>{response.text}</pre>"
    except Exception as e:
        return f"<h1>Erro:</h1><pre>{e}</pre>"

@app.route('/webhook', methods=['GET', 'POST'])
def webhook():
    if request.method == 'POST':
        data = request.json
        print(f"[WEBHOOK] Recebido: {data}")
        return jsonify({"status": "ok"}), 200
    return "Bot Sil Informática - Online", 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
