from flask import Flask, jsonify, request
import requests
import time
import threading

app = Flask(__name__)

EVOLUTION_API_URL = "https://pool-evolution-api-001.cloud.pageup.dev.br"
API_KEY = "c31cdb2d4e5ab4751342ca31e7debeb2"
INSTANCE = "WhatsSilInfo"

# Lista de IDs de mensagens já respondidas (em memória)
mensagens_processadas = set()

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

def buscar_novas_mensagens():
    """Busca as últimas mensagens e responde as novas"""
    global mensagens_processadas
    
    url = f"{EVOLUTION_API_URL}/chat/findMessages/{INSTANCE}"
    headers = {"apikey": API_KEY, "Content-Type": "application/json"}
    data = {"where": {}, "limit": 20}
    
    try:
        response = requests.post(url, json=data, headers=headers, timeout=10)
        resultado = response.json()
        
        mensagens = resultado.get("messages", {}).get("records", [])
        
        for msg in mensagens:
            msg_id = msg.get("id")
            key = msg.get("key", {})
            from_me = key.get("fromMe", False)
            msg_type = msg.get("messageType", "")
            message = msg.get("message", {})
            conversation = message.get("conversation", "")
            
            # Pega o número (remoteJidAlt tem o número real)
            remote_jid_alt = key.get("remoteJidAlt", "")
            number = remote_jid_alt.split("@")[0] if remote_jid_alt else ""
            
            # Filtra: só mensagens recebidas (fromMe=false), só texto (conversation), só se tem número
            if not from_me and msg_type == "conversation" and conversation and number:
                if msg_id not in mensagens_processadas:
                    print(f"[NOVA MSG] De {number}: {conversation}")
                    responder(conversation, number)
                    mensagens_processadas.add(msg_id)
                    print(f"[PROCESSADA] ID: {msg_id}")
    
    except Exception as e:
        print(f"[ERRO POLLING] {e}")

def polling_loop():
    """Loop de polling a cada 10 segundos"""
    print("[POLLING] Iniciado - buscando mensagens a cada 10 segundos")
    while True:
        try:
            buscar_novas_mensagens()
        except Exception as e:
            print(f"[ERRO LOOP] {e}")
        time.sleep(10)

@app.route('/')
def index():
    # Inicia o polling na primeira requisição
    if not threading.active_count() > 1:
        thread = threading.Thread(target=polling_loop, daemon=True)
        thread.start()
        print("[INICIO] Thread de polling iniciada")
    return "Bot Sil Informática - Online (com Polling)"

@app.route('/testar-api')
def testar_api():
    url = f"{EVOLUTION_API_URL}/chat/findMessages/{INSTANCE}"
    headers = {"apikey": API_KEY, "Content-Type": "application/json"}
    data = {"where": {}, "limit": 10}
    try:
        response = requests.post(url, json=data, headers=headers, timeout=10)
        return f"<h1>Resultado da API:</h1><pre>{response.text[:2000]}</pre>"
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
