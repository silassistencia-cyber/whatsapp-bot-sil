from flask import Flask, jsonify, request
import requests
import time
import threading

app = Flask(__name__)

EVOLUTION_API_URL = "https://pool-evolution-api-001.cloud.pageup.dev.br"
API_KEY = "c31cdb2d4e5ab4751342ca31e7debeb2"
INSTANCE = "WhatsSilInfo"

mensagens_processadas = set()
estado_cliente = {}

def send_message(number, text):
    url = f"{EVOLUTION_API_URL}/message/sendText/{INSTANCE}"
    headers = {"apikey": API_KEY, "Content-Type": "application/json"}
    data = {"number": number, "text": text}
    try:
        response = requests.post(url, json=data, headers=headers, timeout=10)
        print(f"[ENVIO] {number}: {response.status_code}")
    except Exception as e:
        print(f"[ENVIO ERRO] {e}")

def menu_principal(number):
    estado_cliente[number] = "inicio"
    send_message(number, 
"Olá! Seja bem-vindo à Sil Informática & Eletrônicos.\n"
"Como posso te ajudar hoje?\n\n"
"1 - Assistência Técnica\n"
"2 - Logística\n"
"3 - Garantia estendida\n"
"4 - Outros assuntos")

def submenu_assistencia(number):
    estado_cliente[number] = "assistencia"
    send_message(number,
"Você escolheu *Assistência Técnica*.\n\n"
"1 - Informática\n"
"2 - Eletrônica")

def submenu_logistica(number):
    estado_cliente[number] = "logistica"
    send_message(number,
"Você escolheu *Logística*.\n"
"Atendemos coleta e despacho de encomendas (Shopee e J&T Express) de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00. Não há atendimento aos sábados.\n\n"
"Como posso te ajudar com a sua encomenda ou entrega?\n\n"
"1 - Shopee\n"
"2 - J&T Express")

def responder(msg_text, number):
    texto = msg_text.lower().strip()
    estado = estado_cliente.get(number, "inicio")
    
    if estado == "inicio":
        if texto == "1":
            submenu_assistencia(number)
        elif texto == "2":
            submenu_logistica(number)
        elif texto == "3":
            estado_cliente[number] = "garantia"
            send_message(number,
"Olá! Você escolheu *Garantia estendida* na *Sil Informática & Eletrônicos*.\n"
"Este canal é para tirar dúvidas sobre o atendimento e acompanhar a situação do produto em garantia pela seguradora.\n"
"Nosso atendimento é de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n"
"Qual é a sua dúvida ou o que você gostaria de saber sobre a situação do aparelho?")
        elif texto == "4":
            estado_cliente[number] = "outros"
            send_message(number,
"Olá! Você escolheu *Outros assuntos* na *Sil Informática & Eletrônicos*.\n"
"Nosso atendimento é de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n"
"Como posso te ajudar hoje? Pode me contar o que você precisa.")
        elif texto in ["oi", "olá", "ola", "oie", "menu", "início", "inicio"]:
            menu_principal(number)
        else:
            send_message(number,
"Desculpe, não entendi. 😊\n\n"
"Digite:\n1 - Assistência Técnica\n2 - Logística\n3 - Garantia estendida\n4 - Outros assuntos\n\n"
"Ou digite *menu* para ver as opções.")
    
    elif estado == "assistencia":
        if texto == "1":
            estado_cliente[number] = "informatica"
            send_message(number,
"Olá! Você escolheu *Informática* na Sil Informática & Eletrônicos.\n"
"Nosso horário normal é de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n"
"Aos sábados, atendimento somente com agendamento antecipado.\n\n"
"Qual equipamento ou serviço de informática você precisa?")
        elif texto == "2":
            estado_cliente[number] = "eletronica"
            send_message(number,
"Olá! Escolheu *Eletrônica* na *Sil Informática & Eletrônicos*.\n"
"O nosso horário normal é de segunda a sexta-feira, das 08:00 às 12:00 e das 13:30 às 18:00.\n"
"Aos sábados, atendimento somente com agendamento antecipado.\n\n"
"Qual equipamento ou serviço de eletrônica precisa?")
        else:
            submenu_assistencia(number)
    
    elif estado == "logistica":
        if texto == "1":
            estado_cliente[number] = "shopee"
            send_message(number,
"Você escolheu *Shopee* na Sil Informática & Eletrônicos.\n"
"Nosso atendimento de logística é de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n"
"Não há atendimento aos sábados.\n\n"
"Como posso te ajudar com o envio ou retirada da Shopee?")
        elif texto == "2":
            estado_cliente[number] = "jt"
            send_message(number,
"Olá! Você escolheu *J&T Express* na *Sil Informática & Eletrônicos*.\n"
"Nosso atendimento é de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n"
"Não há atendimento aos sábados.\n\n"
"Como posso ajudar com a sua encomenda?")
        else:
            submenu_logistica(number)
    
    elif estado in ["informatica", "eletronica", "shopee", "jt", "garantia", "outros"]:
        if texto in ["menu", "início", "inicio", "voltar"]:
            menu_principal(number)
        else:
            send_message(number,
"Recebido! ✅\n"
"Em breve nossa equipe vai te responder.\n\n"
"Se quiser voltar ao menu, digite *menu*.")

def buscar_novas_mensagens():
    global mensagens_processadas
    url = f"{EVOLUTION_API_URL}/chat/findMessages/{INSTANCE}"
    headers = {"apikey": API_KEY, "Content-Type": "application/json"}
    data = {"where": {}, "limit": 20}
    try:
        response = requests.post(url, json=data, headers=headers, timeout=10)
        resultado = response.json()
        mensagens = resultado.get("messages", {}).get("records", [])
        agora = time.time()
        for msg in mensagens:
            msg_id = msg.get("id")
            key = msg.get("key", {})
            from_me = key.get("fromMe", False)
            msg_type = msg.get("messageType", "")
            message = msg.get("message", {})
            conversation = message.get("conversation", "")
            remote_jid_alt = key.get("remoteJidAlt", "")
            number = remote_jid_alt.split("@")[0] if remote_jid_alt else ""
            ts = msg.get("messageTimestamp", 0)
            if (not from_me) and msg_type == "conversation" and conversation and number:
                if (agora - ts) < 90 and msg_id not in mensagens_processadas:
                    print(f"[NOVA MSG] De {number}: {conversation}")
                    responder(conversation, number)
                    mensagens_processadas.add(msg_id)
    except Exception as e:
        print(f"[ERRO POLLING] {e}")

def polling_loop():
    print("[POLLING] Iniciado - buscando mensagens a cada 10 segundos")
    while True:
        try:
            buscar_novas_mensagens()
        except Exception as e:
            print(f"[ERRO LOOP] {e}")
        time.sleep(10)

threading.Thread(target=polling_loop, daemon=True).start()

@app.route('/')
def index():
    return "Bot Sil Informática - Online (com Polling + Menus)"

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
