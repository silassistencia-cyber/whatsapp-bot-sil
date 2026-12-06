from flask import Flask, jsonify, request
import requests
import time
import threading

app = Flask(__name__)

EVOLUTION_API_URL = "https://pool-evolution-api-001.cloud.pageup.dev.br"
API_KEY = "c31cdb2d4e5ab4751342ca31e7debeb2"
INSTANCE = "WhatsSilInfo"

mensagens_processadas = set()
# estado_cliente agora guarda o estado e a hora da última interação
estado_cliente = {} 
# Controla quando o bot deve ficar quieto (quando você assume o atendimento)
pausado_ate = {} 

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
    estado_cliente[number] = {"estado": "inicio", "time": time.time()}
    send_message(number, 
"Olá! Seja bem-vindo à Sil Informática & Eletrônicos. 👋\n"
"Como posso te ajudar hoje?\n\n"
"*1* - Assistência Técnica\n"
"*2* - Logística\n"
"*3* - Garantia estendida\n"
"*4* - Outros assuntos\n\n"
"👉 *Responda com o número da opção desejada.*")

def submenu_assistencia(number):
    estado_cliente[number] = {"estado": "assistencia", "time": time.time()}
    send_message(number,
"Você escolheu *Assistência Técnica*. 🔧\n\n"
"Qual tipo de assistência você precisa?\n\n"
"*1* - Informática\n"
"*2* - Eletrônica\n"
"*0* - Voltar ao menu principal\n\n"
"👉 *Responda com o número da opção desejada.*")

def submenu_logistica(number):
    estado_cliente[number] = {"estado": "logistica", "time": time.time()}
    send_message(number,
"Você escolheu *Logística*. 📦\n\n"
"Atendemos coleta e despacho de encomendas.\n\n"
"Qual transportadora você precisa?\n\n"
"*1* - Shopee\n"
"*2* - J&T Express e TikTok\n"
"*0* - Voltar ao menu principal\n\n"
"👉 *Responda com o número da opção desejada.*")

def responder(msg_text, number):
    texto = msg_text.lower().strip()
    
    # Pega o estado atual e verifica se passou de 10 minutos (600 segundos)
    estado_info = estado_cliente.get(number, {"estado": "inicio", "time": 0})
    if time.time() - estado_info["time"] > 600:
        estado_info["estado"] = "inicio" # Reseta se demorou muito
    
    estado = estado_info["estado"]
    
    # Comandos globais de reset
    if texto in ["0", "menu", "início", "inicio", "voltar"]:
        menu_principal(number)
        return

    if estado == "inicio":
        if texto == "1":
            submenu_assistencia(number)
        elif texto == "2":
            submenu_logistica(number)
        elif texto == "3":
            estado_cliente[number] = {"estado": "garantia", "time": time.time()}
            send_message(number,
"Você escolheu *Garantia estendida*. 🛡️\n"
"Este canal é para tirar dúvidas e acompanhar produtos em garantia.\n\n"
"Qual é a sua dúvida ou o que você gostaria de saber sobre a situação do aparelho?")
        elif texto == "4":
            estado_cliente[number] = {"estado": "outros", "time": time.time()}
            send_message(number,
"Você escolheu *Outros assuntos*. 💬\n"
"Como posso te ajudar hoje? Pode me contar o que você precisa.")
        else:
            # Se digitar qualquer coisa errada no início, volta pro menu
            menu_principal(number)
    
    elif estado == "assistencia":
        if texto == "1":
            estado_cliente[number] = {"estado": "informatica", "time": time.time()}
            send_message(number,
"Você escolheu *Informática*. 💻\n"
"Nosso horário é de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n"
"Aos sábados, fechado.\n\n"
"Qual equipamento ou serviço de informática você precisa?")
        elif texto == "2":
            estado_cliente[number] = {"estado": "eletronica", "time": time.time()}
            send_message(number,
"Você escolheu *Eletrônica*. ⚡\n"
"Nosso horário é de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n"
"Aos sábados, fechado.\n\n"
"Qual equipamento ou serviço de eletrônica você precisa?")
        else:
            # Se errar o número, volta pro menu principal
            menu_principal(number)
    
    elif estado == "logistica":
        if texto == "1":
            estado_cliente[number] = {"estado": "shopee", "time": time.time()}
            send_message(number,
"Você escolheu *Shopee*. 🛍️\n"
"Nosso atendimento é de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n\n"
"📦 *Para Devolução:*\n\n"
"O pacote deve estar bem fechado.\n"
"• Se for a embalagem original da Shopee, ótimo!\n"
"• Se não tiver a original, pode usar outra caixa ou envelope, desde que tenha o tamanho mínimo de 10x15 cm.\n\n"
"Você deve apresentar o código de barras junto com o pacote.\n"
"Se não puder vir pessoalmente, pode enviar o pacote com outra pessoa — basta ela ter o código de barras (pode ser um print do app).\n\n"
"⚠️ *Atenção aos nossos horários:*\n"
"Segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n"
"Sábado: fechado.")
        elif texto == "2":
            estado_cliente[number] = {"estado": "jt", "time": time.time()}
            send_message(number,
"Você escolheu *J&T Express e TikTok*. 🚚\n"
"Nosso atendimento é de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n\n"
"📱 *Para TikTok Shop:*\n"
"Recebemos encomendas de vendedores.\n"
"⚠️ *Horário de corte:* até às 16:00.\n\n"
"🔄 *Para Devoluções:*\n"
"Em breve! Estamos preparando o sistema para receber devoluções.\n\n"
"Como posso te ajudar?")
        else:
            # Se errar o número, volta pro menu principal
            menu_principal(number)
    
    elif estado in ["informatica", "eletronica", "shopee", "jt", "garantia", "outros"]:
        # Cliente já está no atendimento final. Se falar de novo, avisa e volta pro menu
        send_message(number,
"Recebido! ✅\n"
"Em breve nossa equipe vai te responder.\n\n"
"Se quiser ver o menu novamente, digite *0*.")
        # Reseta o estado após a resposta final
        estado_cliente[number] = {"estado": "inicio", "time": time.time()}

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
            
            if not number:
                continue

            # LÓGICA DO MODO HUMANO:
            # Se a mensagem foi enviada POR VOCÊ (from_me), o bot pausa pra esse número por 30 min
            if from_me and msg_type == "conversation":
                pausado_ate[number] = agora + 1800 # 1800 segundos = 30 minutos
                print(f"[MODO HUMANO] Bot pausado para {number} por 30 min.")
                continue

            # Se o bot estiver pausado pra esse número, ignora a mensagem do cliente
            if number in pausado_ate and agora < pausado_ate[number]:
                continue

            # Processa mensagens do cliente
            if (not from_me) and msg_type == "conversation" and conversation:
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
    return "Bot Sil Informática - Online (com Polling + Menus + Modo Humano)"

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
