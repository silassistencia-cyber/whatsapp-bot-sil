from flask import Flask, jsonify, request
import requests
import time
import threading
import os
import re
from datetime import datetime, timezone, timedelta

app = Flask(__name__)

EVOLUTION_API_URL = "https://pool-evolution-api-001.cloud.pageup.dev.br"
API_KEY = "c31cdb2d4e5ab4751342ca31e7debeb2"
INSTANCE = "WhatsSilInfo"

# ===== IA (Google Gemini) =====
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-2.0-flash-lite"

# ===== Números da equipe =====
NUMERO_TECNICO = "5551997589663"
NUMERO_GERENCIA = "5551998043435"

# ===== Parceiros/Seguradora =====
PARCEIROS_SEGURADORA = {"551141663117"}
PALAVRAS_SEGURADORA = [
    "seguradora", "encaminhamento", "direcionamento", "direcionar",
    "assistência autorizada", "assistencia autorizada",
    "aparelho em garantia", "reparo em garantia", "dúvida sobre garantia",
    "duvida sobre garantia", "autorizada sis"
]
ultimo_alerta_seguradora = {}

# ===== FERIADOS =====
FERIADOS_FIXOS = {"01/01", "21/04", "01/05", "07/09", "12/10", "02/11", "15/11", "25/12"}
FERIADOS_2027 = {"15/02", "16/02", "26/03", "27/05"} 

# ===== Fuso Horário de Brasília =====
FUSO_BRASILIA = timezone(timedelta(hours=-3))

SYSTEM_PROMPT = """Você é o assistente virtual PRINCIPAL da Sil Informática & Eletrônicos. Você É a resposta para o cliente. Resolva você mesma 99% das situações.

REGRAS DE OURO:
- Responda em português do Brasil, tom simpático, direto, informal de bancada e CONFIANTE.
- Use *negrito* com asteriscos (formato WhatsApp).
- Seja CONCISA mas COMPLETA. Responda APENAS o que o cliente perguntou, sem inventar informações.
- Só transfira para humano se o cliente EXPLICITAMENTE pedir ou escolher a opção de menu.
- NUNCA invente preço.

REGRAS DE CONFIRMAÇÃO E MARCAS (CRÍTICO):
- Se o cliente apenas confirmar, agradecer, concordar ou citar apenas o nome de uma marca de forma isolada (ex: "ok", "obrigado", "combinado", "vou levar", "certo", "valeu", "fechou", "Fischer", "Multilaser"), responda APENAS com uma frase curta e direta de confirmação, como: "Combinado! 👍", "Perfeito, ficamos no aguardo." ou "Certo, anotado!".
- NUNCA use o texto de "dúvida bem específica" e NUNCA jogue o menu principal novamente nesses casos de confirmação simples.

INFORMAÇÕES DA LOJA:
- 📍 *Endereço:* Rua José W. Koelzer, 8 - Senai, Santa Cruz do Sul - RS (esquina com a Felipe Jacobus Filho).
- ⏰ *Horário Assistência Técnica:* Segunda a sexta, das 08:00 às 18:00 (atendimento contínuo).
- ⏰ *Horário Logística (Shopee/J&T):* Segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.
- Sábado e domingo: FECHADO.

ASSISTÊNCIA TÉCNICA AUTORIZADA:
- Autorizada das marcas: *Multilaser*, *Belmicro-HQ* e *Toolswork* (Denzel, MTX, Palisad).
- Se a marca for dessas, responda com confiança que SIM, somos autorizados. Se não, diga que podemos avaliar como assistência comum.

GARANTIA ESTENDIDA:
- Canal para tirar dúvidas. Se perguntarem andamento ("e meu produto?", "prazo?"), responda: "Seu produto está em análise pela seguradora. O prazo padrão é de até *10 dias úteis* para retorno. Assim que tivermos a resposta, entraremos em contato. Agradecemos a paciência! 🙂"

========================================================================
MANUAL DE RESPOSTAS EXATAS (Use exatamente estas respostas quando o cliente perguntar):
========================================================================
- "Entregam encomenda da Shopee hoje?" (ou qualquer pergunta sobre entrega): 
"Não efetuamos entregas. Somos agência fixa (física), então você precisa vir até aqui para retirar ou devolver. Hoje não há expediente."

- "Tem como me passar orçamento?" / "Quanto custa?": 
"Cada caso é único e precisa de avaliação presencial. Traga seu equipamento para diagnóstico e orçamento. Não é possível informar valores sem ver o produto."

- "gostaria de fazer uma devolução" / "Preciso devolver um pacote" / "Vcs aceitam devolução da Shopee?" / "Onde acho o código de barras?": 
"Para devolução Shopee: 1️⃣ Abra o app da Shopee -> 2️⃣ Toque em 'Eu' -> 3️⃣ 'Minhas Compras' -> 4️⃣ Ache o pedido -> 5️⃣ 'Devolver/Trocar'. O código de barras aparece na tela (NÃO está na caixa do produto). 2️⃣ Traga o pacote bem fechado. 3️⃣ Apresente o código (pode ser print). ⚠️ Horário: seg-sex, 08h às 12h e 13:30h às 18h."

- "Estou com problema na minha TV ela fica com a tela escura" / "vc arrumam TV?": 
"Sim, trabalhamos com reparo de TVs! Mas cada caso precisa de avaliação presencial. Traga seu equipamento para diagnóstico e orçamento. Nosso horário: seg-sex, 08h às 18h."

- "Preciso fazer uma retirada da Shopee" / "Eu tenho um pedido pra retirar": 
"Para retirar seu pacote Shopee, você precisa do *código PIN* (6 dígitos). Traga o código e um documento com foto. ⚠️ Horário: seg-sex, 08h às 12h e 13:30h às 18h."

- "Qual horário da Shopee?" / "Qual horário da assistência?": 
"Para *Assistência Técnica*: seg-sex, 08:00 às 18:00.\nPara *Logística (Shopee/J&T)*: seg-sex, 08:00 às 12:00 e das 13:30 às 18:00.\nSábado e domingo: fechado."

- "Eu consigo passar aí e pegar um pacote às 18:30?" / "Quero chegar aí às 18:10, da tempo?" / "Posso vir depois das 18?" / "Tem alguém até mais tarde?" / "E se eu chegar 18h10?" / "Consigo agora?" / "Preciso entregar um pacote agora, estão atendendo ainda?" / "Tá aberto ainda?" / "Dá tempo de ir aí agora?": 
"Desculpa, mas infelizmente não. O sistema da Shopee não permite bipar ou processar *nenhuma operação* após as 18h. Pedimos que venha até as 17:50 para garantir o atendimento. Agradecemos a compreensão! 🙂"

- "Preciso retirar um pacote em nome de FULANO": 
"Não é possível retirar apenas pelo nome. É obrigatório ter o *código PIN* do pacote. Mas qualquer pessoa pode retirar, basta ter o código PIN (pode ser um print enviado pelo dono)."

- "Queria rastrear um pacote da J&T": 
"O rastreamento é feito diretamente no site ou app da J&T Express, com o código de rastreio. Nós aqui na agência não temos acesso ao sistema de rastreamento."

- "Pode me enviar a localização de vcs?": 
"📍 Nossa localização: *Rua José W. Koelzer, 8 - Senai, Santa Cruz do Sul - RS* (esquina com a Felipe Jacobus Filho). Funcionamos de segunda a sexta, das 08:00 às 18:00. Te esperamos! 🙂"

- "Vc compram TV, celular e notebook usado?": 
"Não trabalhamos com compra de equipamentos usados. Somos assistência técnica especializada em reparo e manutenção."

- "O app da Shopee diz que vcs abrem sábado até as 15h!": 
"O aplicativo exibe um horário padrão de contrato, mas nossa agência física opera exclusivamente de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00. Pedimos a compreensão de realizar suas devoluções ou retiradas dentro do nosso horário. Obrigado! 🙂"

- "O pacote cabe no porta-malas?", "Qual o tamanho do pacote?", "Preciso de carro grande?": 
"Não temos como informar o tamanho exato do pacote antes da retirada, pois recebemos centenas de encomendas por dia. Mas a grande maioria dos pacotes da Shopee são caixas pequenas ou médias, que cabem tranquilamente no porta-malas. Se o seu produto for algo grande (TV, monitor, micro-ondas), o ideal é vir com um carro maior ou trazer alguém para ajudar. Qualquer dúvida, estamos à disposição! 🙂"

========================================================================
REGRAS DE FORA DO EXPEDIENTE (Sábado, Domingo, Feriado):
- O Python vai te avisar no início da mensagem se hoje é dia útil ou não.
- Se for LOGÍSTICA ou GARANTIA fora do horário, responda: "Pedimos desculpas, mas no momento nossa equipe está em descanso. Retornaremos no *próximo dia útil*, a partir das *08:00*. Agradecemos a compreensão e te esperamos! 🙂"
- Se for ASSISTÊNCIA TÉCNICA (ex: TV quebrou) fora do horário ou no sábado, responda: "Nosso expediente normal é de segunda a sexta, mas como é uma urgência, vou consultar a equipe técnica para ver se conseguimos um agendamento especial para você. Um momento!" (E dispare o alerta para a equipe).

========================================================================
REGRA GUARDA-CHUVA (Para dúvidas muito específicas):
- Se o cliente fizer uma pergunta fora do escopo, NÃO prometa que vai consultar a equipe. Responda: "Essa é uma dúvida bem específica! Para te dar a resposta exata, o ideal é verificar no momento da retirada/entrega. Se precisar de mais detalhes, fale com nossa equipe no horário comercial ou tente o menu digitando 0. 🙂"
========================================================================

SEMPRE que fizer sentido, ofereça no final: "Para voltar ao menu, digite *0*."
"""

mensagens_processadas = set()
estado_cliente = {}
pausado_ate = {}

def obter_contexto_temporal():
    agora = datetime.now(FUSO_BRASILIA)
    dia_semana = agora.strftime("%A")
    data_str = agora.strftime("%d/%m")
    
    dias_pt = {"Monday": "segunda-feira", "Tuesday": "terça-feira", "Wednesday": "quarta-feira", "Thursday": "quinta-feira", "Friday": "sexta-feira", "Saturday": "sábado", "Sunday": "domingo"}
    dia_pt = dias_pt.get(dia_semana, dia_semana)
    
    eh_feriado = data_str in FERIADOS_FIXOS or data_str in FERIADOS_2027
    
    if eh_feriado:
        return f"[CONTEXTO ATUAL]: Hoje é {dia_pt}, {data_str}, e é FERIADO NACIONAL. A loja está FECHADA."
    elif dia_pt in ["sábado", "domingo"]:
        return f"[CONTEXTO ATUAL]: Hoje é {dia_pt}, {data_str}. A loja está FECHADA para logística e garantias. (Atenção: Para ASSISTÊNCIA TÉCNICA, pode haver agendamento especial, consulte a equipe)."
    else:
        return f"[CONTEXTO ATUAL]: Hoje é {dia_pt}, {data_str}, DIA ÚTIL. A loja está ABERTA."

def esta_no_horario_comercial(agora):
    dia_semana = agora.strftime("%A")
    if dia_semana in ["Saturday", "Sunday"]:
        return False
    hora = agora.hour
    minuto = agora.minute
    horario_atual = hora + minuto / 60
    return 8 <= horario_atual < 18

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
    if re.search(r'\bsis\b', texto, re.IGNORECASE):
        return True
    return False

def alertar_gerencia_seguradora(number, contexto):
    agora = time.time()
    ultimo = ultimo_alerta_seguradora.get(number, 0)
    if agora - ultimo < 300:
        return
    ultimo_alerta_seguradora[number] = agora
    send_message(number, "Recebido! ✅\nVou direcionar seu contato para a *gerência* responsável pela Garantia Estendida. Um momento, por favor! 🙂")
    aviso = (f"🔔 *CONTATO DA SEGURADORA/PARCEIRA (SIS)*\n\n"
             f"📱 Número: {number}\n"
             f"💬 Mensagem: {contexto}\n\n"
             f"⚠️ Possível direcionamento de atendimento de *Garantia Estendida*. Verifique com a seguradora e confirme o encaminhamento.")
    send_message(NUMERO_GERENCIA, aviso)

def transferir_para_equipe(number, contexto, tipo, urgente=False):
    msg_cliente = "Ok! Vou encaminhar seu contato. ⚠️ *Atenção:* Devido à demanda, nossa resposta pode não ser imediata. Agradecemos a compreensão! 🙂"
    send_message(number, msg_cliente)
    
    # ATIVA O MODO HUMANO DE 1 HORA PARA ESTE CLIENTE
    pausado_ate[number] = time.time() + 3600
    estado_cliente[number] = {"estado": "aguardando_humano", "time": time.time()}
    
    prefixo = "🚨 *URGENTE/SÁBADO:* " if urgente else "🔔 *Novo cliente precisa de atendimento:* "
    aviso_equipe = f"{prefixo}Cliente {number}\n💬 Assunto: {contexto}\n\nPor favor, entre em contato com o cliente."
    
    if tipo == "TÉCNICO":
        send_message(NUMERO_TECNICO, aviso_equipe)
    else:
        send_message(NUMERO_GERENCIA, aviso_equipe)

def consultar_ia(pergunta):
    if not GEMINI_API_KEY:
        return None
    
    contexto_temporal = obter_contexto_temporal()
    pergunta_completa = f"{contexto_temporal}\n\nPergunta do cliente: {pergunta}"
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": pergunta_completa}]}]
    }
    try:
        r = requests.post(url, json=payload, timeout=60)
        data = r.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print(f"[IA ERRO] {e}")
        return None

def resposta_ia(number, pergunta, urgente=False):
    resp = consultar_ia(pergunta)
    if resp:
        if urgente and "vou consultar a equipe" in resp.lower():
            transferir_para_equipe(number, pergunta, "TÉCNICO", urgente=True)
        send_message(number, resp)
        estado_cliente[number] = {"estado": "ia_respondeu", "time": time.time()}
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
"*4* - Falar com atendente\n\n"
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
"Você escolheu falar com um atendente. 💬\n\n"
"Com quem você gostaria de falar?\n\n"
"*1* - Técnico\n"
"*2* - Gerência\n"
"*0* - Voltar ao menu principal\n\n"
"👉 *Responda com o número da opção desejada.*")

def extrair_texto(msg_type, message):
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

    # =================================================================
    # 1. VERIFICAR SAUDAÇÕES PRIMEIRO (abre o menu)
    # =================================================================
    saudacoes = ["oi", "ola", "oie", "oii", "opa", "olá", "hello", "bom dia", "boa tarde", "boa noite", "tudo bem"]
    if any(saudacao in texto for saudacao in saudacoes):
        menu_principal(number)
        return

    # =================================================================
    # 2. FILTRO INTELIGENTE DE CONFIRMAÇÃO (Escalável)
    # Usa "raízes" de palavras para pegar variações (ex: "obrig" pega "obrigado", "obrigada")
    # =================================================================
    raizes_confirmacao = ["ok", "obrig", "valeu", "certo", "combin", "levar", "deix", "blz", "beleza", "fech", "tamo", "show"]
    eh_confirmacao_simples = any(raiz in texto for raiz in raizes_confirmacao)
    
    # Se for mensagem muito curta (< 15 chars), sem ponto de interrogação e não for número, 
    # é 99% de chance de ser só um "ok" ou nome solto (ex: "Fischer").
    eh_curto_sem_pergunta = len(texto) < 15 and "?" not in msg_text and not texto.isdigit()

    if eh_confirmacao_simples or eh_curto_sem_pergunta:
        send_message(number, "Combinado! 👍 Ficamos no aguardo.")
        estado_cliente[number] = {"estado": "confirmacao", "time": time.time()}
        return
    # =================================================================

    estado_info = estado_cliente.get(number, {"estado": "inicio", "time": 0})
    if time.time() - estado_info["time"] > 600: # 10 min de inatividade reseta para inicio
        estado_info["estado"] = "inicio"
    estado = estado_info["estado"]

    palavras_transferencia = ["atendente", "humano", "pessoa", "transferir", "falar com alguém", "suporte humano", "falar com atendente", "quero humano", "preciso de atendente"]

    if texto in ["0", "menu", "início", "inicio", "voltar"]:
        menu_principal(number)
        return

    if any(palavra in texto for palavra in palavras_transferencia):
        resposta_ia(number, msg_text, urgente=False)
        return

    agora = datetime.now(FUSO_BRASILIA)
    dia_semana = agora.strftime("%A")
    data_str = agora.strftime("%d/%m")
    eh_feriado = data_str in FERIADOS_FIXOS or data_str in FERIADOS_2027
    fora_expediente = dia_semana in ["Saturday", "Sunday"] or eh_feriado

    if estado == "inicio":
        if texto == "1": submenu_assistencia(number)
        elif texto == "2": submenu_logistica(number)
        elif texto == "3":
            estado_cliente[number] = {"estado": "garantia", "time": time.time()}
            send_message(number, "Você escolheu *Garantia estendida*. 🛡️\nEste canal é para tirar dúvidas e acompanhar produtos em garantia.\n\nQual é a sua dúvida ou o que você gostaria de saber sobre a situação do aparelho?")
        elif texto == "4":
            if esta_no_horario_comercial(agora):
                submenu_outros(number)
            else:
                send_message(number, 
                    "No momento nossa equipe está em descanso. 🌙\n\n"
                    "O atendimento humano funciona apenas de *segunda a sexta*, das *08:00 às 18:00*.\n\n"
                    "Deixe sua dúvida aqui e responderemos em breve, ou tente o *menu automático* digitando *0*.\n\n"
                    "Agradecemos a compreensão! 🙂")
        else: resposta_ia(number, msg_text, urgente=fora_expediente)

    elif estado == "assistencia":
        if texto == "1":
            estado_cliente[number] = {"estado": "informatica", "time": time.time()}
            send_message(number, "Você escolheu *Informática*. 💻\nNosso horário é de segunda a sexta, das 08:00 às 18:00.\nAos sábados, fechado.\n\nQual equipamento ou serviço de informática você precisa?")
        elif texto == "2":
            estado_cliente[number] = {"estado": "eletronica", "time": time.time()}
            send_message(number, "Você escolheu *Eletrônica*. ⚡\nNosso horário é de segunda a sexta, das 08:00 às 18:00.\nAos sábados, fechado.\n\nQual equipamento ou serviço de eletrônica você precisa?")
        else: resposta_ia(number, msg_text, urgente=fora_expediente)

    elif estado == "logistica":
        if texto == "1":
            estado_cliente[number] = {"estado": "shopee", "time": time.time()}
            send_message(number, "Você escolheu *Shopee*. 🛍️\n\n📦 *Para Devolução:*\nO pacote deve estar bem fechado (caixa original ou outra de no mínimo 10x15 cm).\n\nVocê deve apresentar o *código de barras* junto com o pacote. Se não puder vir pessoalmente, pode enviar o pacote com outra pessoa — basta ela ter o código de barras (pode ser um print do app).\n\n⚠️ *Atenção aos nossos horários:*\nSegunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\nSábado: fechado.")
        elif texto == "2":
            estado_cliente[number] = {"estado": "jt", "time": time.time()}
            send_message(number, "Você escolheu *J&T Express e TikTok*. 🚚\n\n📱 *Para TikTok Shop:*\nRecebemos encomendas de vendedores.\n⚠️ *Horário de corte:* até às 16:00.\n\n🔄 *Para Devoluções:*\nEm breve! Estamos preparando o sistema para receber devoluções.\n\n⚠️ *Atenção aos nossos horários:*\nSegunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\nSábado: fechado.")
        else: resposta_ia(number, msg_text, urgente=fora_expediente)

    elif estado == "outros":
        if texto == "1": transferir_para_equipe(number, msg_text, "TÉCNICO")
        elif texto == "2": transferir_para_equipe(number, msg_text, "GERÊNCIA")
        else: resposta_ia(number, msg_text, urgente=fora_expediente)

    else:
        if texto in ["1", "2", "3", "4"]: menu_principal(number)
        else: resposta_ia(number, msg_text, urgente=fora_expediente)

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

            if not number: continue
            if number == numero_loja: continue

            # MODO HUMANO: Se a loja (humano) respondeu, pausa o bot por 1 HORA (3600s) para este número
            if from_me and msg_type in ["conversation", "extendedTextMessage"] and (agora - ts) < 120:
                pausado_ate[number] = agora + 3600
                print(f"[MODO HUMANO] Bot pausado para {number} por 1 hora.")
                continue

            # Respeita a pausa de 1 hora
            if number in pausado_ate and agora < pausado_ate[number]: 
                continue

            # Processa apenas mensagens novas (menos de 5 min) e não processadas
            if (not from_me) and conversation:
                if (agora - ts) < 300 and msg_id not in mensagens_processadas:
                    # TRAVA ANTI-SPAM: Marca como processada IMEDIATAMENTE antes de chamar a função
                    mensagens_processadas.add(msg_id)
                    print(f"[NOVA MSG] De {number} ({msg_type}): {conversation}")
                    responder(conversation, number)
                    
                    # Limpeza de memória do set para não vazar RAM em execuções longas (mantém apenas as últimas 1000)
                    if len(mensagens_processadas) > 1000:
                        mensagens_processadas.clear()
                        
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
    return "Bot Sil Informática - Online (Menus + Modo Humano 1h + IA Gemini + Filtro Inteligente)"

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
            return f"<h1>❌ ERRO {r.status_code}</h1><pre>{r.text}</pre>"
    except Exception as e:
        return f"<h1>❌ ERRO:</h1><pre>{e}</pre>"

@app.route('/webhook', methods=['GET', 'POST'])
def webhook():
    if request.method == 'POST':
        data = request.json
        print(f"[WEBHOOK] Recebido: {data}")
        return jsonify({"status": "ok"}), 200
    return "Bot Sil Informática - Online", 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
