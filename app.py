from flask import Flask, jsonify, request
import requests
import time
import threading
import os
import re

app = Flask(__name__)

EVOLUTION_API_URL = "https://pool-evolution-api-001.cloud.pageup.dev.br"
API_KEY = "c31cdb2d4e5ab4751342ca31e7debeb2"
INSTANCE = "WhatsSilInfo"

# ===== IA (Google Gemini) - Chave segura no Render =====
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-3.5-flash-lite"

# ===== Números da equipe =====
NUMERO_TECNICO = "5551997589663"    # Técnico
NUMERO_GERENCIA = "5551998043435"   # Gerência (Silvana)

# ===== Parceiros/Seguradora (SIS) =====
PARCEIROS_SEGURADORA = {"551141663117"}
PALAVRAS_SEGURADORA = [
    "seguradora", "encaminhamento", "direcionamento", "direcionar",
    "assistência autorizada", "assistencia autorizada",
    "aparelho em garantia", "reparo em garantia", "dúvida sobre garantia",
    "duvida sobre garantia", "autorizada sis"
]
ultimo_alerta_seguradora = {}

SYSTEM_PROMPT = """Você é o assistente virtual PRINCIPAL da Sil Informática & Eletrônicos. Você É a resposta para o cliente — não um triador. Resolva você mesma 99% das situações.

REGRAS DE OURO:
- Responda em português do Brasil, tom simpático, direto e CONFIANTE.
- Use *negrito* com asteriscos (formato WhatsApp).
- Seja CONCISA mas COMPLETA: responda APENAS o que o cliente perguntou, sem inventar informações fora do contexto. Não enrole, mas também não corte a resposta pela metade — se precisar de mais linhas para responder completo, use quantas forem necessárias.
- Você resolve! Só transfira para atendente humano se o cliente EXPLICITAMENTE pedir ("quero falar com atendente", "preciso de humano", "transferir") ou escolher a opção de menu correspondente.
- NUNCA invente preço, endereço, telefone ou formas de pagamento.

INFORMAÇÕES DA LOJA:
- Horários: segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00. Sábado e domingo: FECHADO.

ASSISTÊNCIA TÉCNICA AUTORIZADA:
- Somos assistência técnica autorizada de fábrica das marcas: *Multilaser*, *Belmicro-HQ* e *Toolswork* (que inclui *Denzel*, *MTX* e *Palisad*).
- Se perguntarem sobre conserto de roçadeira, furadeira, aparador de grama, motosserra, ferramenta ou eletrodoméstico dessas marcas, responda com confiança que SIM, somos autorizados e podemos avaliar o equipamento.
- Se a marca for fora dessas, diga que não somos autorizados daquela marca específica, mas podemos avaliar o equipamento como assistência comum (avaliação presencial).
- AVISE SEMPRE: "Cada caso é único e precisa de avaliação presencial. Traga seu equipamento para que possamos fazer um diagnóstico preciso e passar o orçamento certinho. Não é possível informar valores sem ver o produto."

PARA INFORMÁTICA E ELETRÔNICA:
- Explique os serviços com confiança: manutenção, formatação, troca de peças, limpeza, upgrade, reparo em nível de placa, ressolda, leitura e gravação de BIOS, conserto de fontes, TVs e eletrônicos em geral.
- Seja acolhedora e confiante. NÃO transfira.

PARA LOGÍSTICA (Shopee, J&T, TikTok):
- Dê TODAS as informações sobre devolução, retirada, horários, código PIN, embalagem, etc.
- **REGRA DE OURO DA SHOPEE:** O código de barras para devolução NÃO está na caixa do produto. Ele é gerado DENTRO do aplicativo da Shopee (em "Minhas Compras" > "Devolver/Trocar"). O cliente precisa abrir o app, gerar o código e mostrar na loja (pode ser pelo celular dele ou um print).
- Você tem todas as respostas! NÃO transfira.

PARA GARANTIA ESTENDIDA:
- Explique que é um canal para tirar dúvidas e acompanhar produtos em garantia pela seguradora.
- Se o cliente perguntar sobre o ANDAMENTO do produto em garantia ("como está?", "e meu produto?", "andamento?", "prazo?", "quando fica pronto?", "já tem resposta?"), responda SEMPRE: "Seu produto está em análise pela seguradora. O prazo padrão é de até *10 dias úteis* para retorno. Assim que tivermos a resposta (aprovação ou ressarcimento), entraremos em contato. Agradecemos a paciência! 🙂"
- Responda o que puder com as informações que tem. NÃO transfira.

SEMPRE que fizer sentido, ofereça no final: "Para voltar ao menu, digite *0*."

Se o cliente mandar só um número ou algo fora de contexto, tente entender e responda de forma útil dentro desses dados."""

mensagens_processadas = set()
estado_cliente = {}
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

def eh_contato_seguradora(number, texto):
    if number in PARCEIROS_SEGURADORA:
        return True
    if any(p in texto for p in PALAVRAS_SEGURADORA):
        return True
    if re.search(r'\bsis\b', texto):
        return True
    return False

def alertar_gerencia_seguradora(number, contexto):
    agora = time.time()
    ultimo = ultimo_alerta_seguradora.get(number, 0)
    if agora - ultimo < 300:
        return
    ultimo_alerta_seguradora[number] = agora
    send_message(number,
"Recebido! ✅\nVou direcionar seu contato para a *gerência* responsável pela Garantia Estendida. Um momento, por favor! 🙂")
    aviso = (f"🔔 *CONTATO DA SEGURADORA/PARCEIRA (SIS)*\n\n"
             f"📱 Número: {number}\n"
             f"💬 Mensagem: {contexto}\n\n"
             f"⚠️ Possível direcionamento de atendimento de *Garantia Estendida*. Verifique com a seguradora e confirme o encaminhamento.")
    send_message(NUMERO_GERENCIA, aviso)
    print(f"[SEGURADORA] {number} -> Gerência (Silvana)")

def transferir_para_equipe(number, contexto, tipo):
    msg_cliente = "Ok! Vou encaminhar seu contato. ⚠️ *Atenção:* Devido à demanda, nossa resposta pode não ser imediata. Agradecemos a compreensão! 🙂\n\nPara voltar ao menu, digite *0*."
    send_message(number, msg_cliente)
    
    aviso_equipe = f"🔔 *Novo cliente precisa de atendimento ({tipo})!*\n\n📱 Número: {number}\n💬 Último assunto: {contexto}\n\nPor favor, entre em contato com o cliente."
    
    if tipo == "TÉCNICO":
        send_message(NUMERO_TECNICO, aviso_equipe)
        print(f"[TRANSFERÊNCIA] {number} -> Técnico")
    else:
        send_message(NUMERO_GERENCIA, aviso_equipe)
        print(f"[TRANSFERÊNCIA] {number} -> Gerência")

def consultar_ia(pergunta):
    if not GEMINI_API_KEY:
        print("[IA] Chave Gemini não configurada no Render!")
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": pergunta}]}]
    }
    try:
        r = requests.post(url, json=payload, timeout=60)
        data = r.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print(f"[IA ERRO] {e}")
        return None

def resposta_ia(number, pergunta):
    resp = consultar_ia(pergunta)
    if resp:
        send_message(number, resp)
        estado_cliente[number]["time"] = time.time()
    else:
        estado = estado_cliente.get(number, {}).get("estado", "inicio")
        if estado in ["informatica", "eletronica", "shopee", "jt", "garantia", "outros"]:
            send_message(number, "Recebido! ✅\nEm breve nossa equipe vai te responder.\n\nPara voltar ao menu, digite *0*.")
        elif estado == "assistencia":
            submenu_assistencia(number)
        elif estado == "logistica":
            submenu_logistica(number)
        else:
            menu_principal(number)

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

def submenu_outros(number):
    estado_cliente[number] = {"estado": "outros", "time": time.time()}
    send_message(number,
"Você escolheu *Outros assuntos*. 💬\n\n"
"Com quem você gostaria de falar?\n\n"
"*1* - Falar com Técnico\n"
"*2* - Falar com Gerência\n"
"*0* - Voltar ao menu principal\n\n"
"👉 *Responda com o número da opção desejada.*")

def extrair_texto(msg_type, message):
    """Extrai o texto de diferentes tipos de mensagem"""
    if msg_type == "conversation":
        return message.get("conversation", "")
    elif msg_type == "extendedTextMessage":
        return message.get("extendedTextMessage", {}).get("text", "")
    elif msg_type == "imageMessage":
        return message.get("imageMessage", {}).get("caption", "")
    elif msg_type == "documentMessage":
        return message.get("documentMessage", {}).get("caption", "")
    return ""

def responder(msg_text, number):
    texto = msg_text.lower().strip()

    if eh_contato_seguradora(number, texto):
        alertar_gerencia_seguradora(number, msg_text)
        return

    estado_info = estado_cliente.get(number, {"estado": "inicio", "time": 0})
    if time.time() - estado_info["time"] > 600:
        estado_info["estado"] = "inicio"
    estado = estado_info["estado"]

    palavras_transferencia = ["atendente", "humano", "pessoa", "transferir", "falar com alguém", "suporte humano", "falar com atendente", "quero humano", "preciso de atendente"]

    if texto in ["0", "menu", "início", "inicio", "voltar"]:
        menu_principal(number)
        return

    if texto in ["oi", "ola", "oie", "oii", "opa", "olá", "hello", "bom dia", "boa tarde", "boa noite", "tudo bem"]:
        menu_principal(number)
        return

    if any(palavra in texto for palavra in palavras_transferencia):
        submenu_outros(number)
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
            submenu_outros(number)
        else:
            resposta_ia(number, msg_text)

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
            resposta_ia(number, msg_text)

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
            resposta_ia(number, msg_text)

    elif estado == "outros":
        if texto == "1":
            transferir_para_equipe(number, msg_text, "TÉCNICO")
        elif texto == "2":
            transferir_para_equipe(number, msg_text, "GERÊNCIA")
        else:
            resposta_ia(number, msg_text)

    else:
        if texto in ["1", "2", "3", "4"]:
            menu_principal(number)
        else:
            resposta_ia(number, msg_text)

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
        numero_loja = "555195188818"

        for msg in mensagens:
            msg_id = msg.get("id")
            key = msg.get("key", {})
            from_me = key.get("fromMe", False)
            msg_type = msg.get("messageType", "")
            message = msg.get("message", {})
            remote_jid_alt = key.get("remoteJidAlt", "")
            number = remote_jid_alt.split("@")[0] if remote_jid_alt else ""
            ts = msg.get("messageTimestamp", 0)

            conversation = extrair_texto(msg_type, message)

            if not number:
                continue

            if number == numero_loja:
                continue

            if from_me and msg_type in ["conversation", "extendedTextMessage"] and (agora - ts) < 120:
                pausado_ate[number] = agora + 300
                print(f"[MODO HUMANO] Bot pausado para {number} por 5 min.")
                continue

            if number in pausado_ate and agora < pausado_ate[number]:
                continue

            if (not from_me) and conversation:
                if (agora - ts) < 300 and msg_id not in mensagens_processadas:
                    print(f"[NOVA MSG] De {number} ({msg_type}): {conversation}")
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
    return "Bot Sil Informática - Online (Menus + Modo Humano + IA Gemini)"

@app.route('/testar-ia')
def testar_ia():
    if not GEMINI_API_KEY:
        return "<h1>❌ Chave Gemini NÃO configurada no Render!</h1>"
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "systemInstruction": {"parts": [{"text": "Você é um assistente útil."}]},
        "contents": [{"role": "user", "parts": [{"text": "Diga apenas: IA FUNCIONANDO"}]}]
    }
    try:
        r = requests.post(url, json=payload, timeout=60)
        if r.status_code == 200:
            data = r.json()
            resp = data["candidates"][0]["content"]["parts"][0]["text"]
            return f"<h1>✅ IA FUNCIONANDO!</h1><p>Resposta: {resp}</p><p>Modelo: {GEMINI_MODEL}</p>"
        else:
            return f"<h1>❌ ERRO {r.status_code}</h1><pre>{r.text}</pre><p>Modelo: {GEMINI_MODEL}</p>"
    except Exception as e:
        return f"<h1>❌ ERRO:</h1><pre>{e}</pre>"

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
