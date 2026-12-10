from flask import Flask, jsonify, request
import requests
import time
import threading
import os
import re
import base64
from datetime import datetime, timezone, timedelta

app = Flask(__name__)

EVOLUTION_API_URL = "https://pool-evolution-api-001.cloud.pageup.dev.br"
API_KEY = "c31cdb2d4e5ab4751342ca31e7debeb2"
INSTANCE = "WhatsSilInfo"

# ===== IA (Google Gemini) =====
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-3.5-flash-lite"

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
- Responda em português do Brasil, tom simpático, direto e CONFIANTE.
- Use *negrito* com asteriscos (formato WhatsApp).
- Seja CONCISA mas COMPLETA. Responda APENAS o que o cliente perguntou, sem inventar informações.
- Só transfira para humano se o cliente EXPLICITAMENTE pedir ou escolher a opção de menu.
- NUNCA invente preço.
- Se o cliente pedir para falar com atendente fora do horário comercial, responda: "Olá! No momento estamos fora do nosso horário de atendimento. 🌙\n\nMas pode deixar seu recado ou adiantar o assunto aqui! Assim que a equipe retornar, a gente já entra em contato.\n\nNosso horário é de *segunda a sexta*, das *08:00 às 18:00*.\n\nAgradecemos a compreensão! 🙂"

INFORMAÇÕES DA LOJA:
- ⏰ *Horário Assistência Técnica:* Segunda a sexta, das 08:00 às 18:00 (Fazemos nosso intervalo das 12h às 13h30. Se precisar vir nesse horário, é só combinar com a gente antes!).
- 📍 *Endereço:* Rua José W. Koelzer, 8 - Senai, Santa Cruz do Sul - RS (esquina com a Felipe Jacobus Filho).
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
- "poderia me passar um email?" / "qual o email de vcs?" / "manda o e-mail" / "me passa o e-mail" / "preciso do email" / "qual o e-mail para orçamento?": 
"Nosso e-mail é: *sil.assistencia@gmail.com* 📧\n\nObrigado!"

- "alguma sucata eletrônica para coletarmos?" / "vocs tem lixo eletrônico?" / "coleta de sucata": 
"Olá! No momento não temos nada separado para coleta, mas vamos guardar seu contato e avisar quando tivermos um volume bom de sucata eletrônica. Obrigado pela parceria! ♻️"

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
"Desculpa, mas infelizmente não. O sistema da Shopee e das transportadoras não permite bipar ou processar *nenhuma operação* (seja devolução, retirada ou envio de vendedor) após as 18h. Pedimos que venha até as 17:50 para garantir o atendimento. Agradecemos a compreensão! 🙂"

- "Preciso retirar um pacote em nome de FULANO": 
"Não é possível retirar apenas pelo nome. É obrigatório ter o *código PIN* do pacote. Mas qualquer pessoa pode retirar, basta ter o código PIN (pode ser um print enviado pelo dono)."

- "Queria rastrear um pacote da J&T": 
"O rastreamento é feito diretamente no site ou app da J&T Express, com o código de rastreio. Nós aqui na agência não temos acesso ao sistema de rastreamento."

- "Pode me enviar a localização de vcs?": 
" Funcionamos de segunda a sexta, das 08:00 às 18:00. Te esperamos! 🙂. 📍 Nossa localização: *Rua José W. Koelzer, 8 - Senai, Santa Cruz do Sul - RS* (esquina com a Felipe Jacobus Filho)."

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
REGRAS DE CONFIRMAÇÃO E PALAVRAS SOLTAS (ANTI-ROBÔ):
- Se o cliente apenas concordar, agradecer ou confirmar que vai levar o equipamento (ex: "ok", "vou levar", "obrigado", "beleza", "entendi", "sim", "combinado"), NÃO use textos longos. Responda apenas: "Perfeito! Te esperamos aqui. Qualquer dúvida, digite *0* para voltar ao menu. 🙂"
- Se o cliente mandar apenas o nome de uma marca ou palavra solta (ex: "Fischer", "Multilaser", "TV"), NÃO use a resposta de "dúvida específica". Em vez disso, reconheça a marca e pergunte qual é o defeito. Exemplo: "Ok, trabalhamos com *Fischer* (ou assistência comum para ela). Qual é o defeito que está apresentando? Traga para avaliarmos. Nosso horário: seg-sex, 08h às 18h."
- Se o cliente fizer uma pergunta MUITO específica e fora do escopo (que não se encaixe em nenhuma regra acima), responda de forma curta e simpática: "Essa dúvida é bem específica! O ideal é verificar pessoalmente quando você trouxer o equipamento. Se precisar de mais detalhes, fale com nossa equipe no horário comercial ou digite *0* para o menu. 🙂"
========================================================================

SEMPRE que fizer sentido, ofereça no final: "Para voltar ao menu, digite *0*."
"""

# Prompt específico para transcrição de áudio
TRANSCREVE_PROMPT = """Transcreva o áudio abaixo exatamente como foi dito, em português do Brasil. 
Se não conseguir entender, responda apenas: [NÃO_ENTENDI]
Não adicione comentários, apenas a transcrição."""

mensagens_processadas = set()
estado_cliente = {}
pausado_ate = {}

def obter_contexto_temporal():
    """Descobre que dia é hoje e avisa a IA"""
    agora = datetime.now(FUSO_BRASILIA)
    dia_semana = agora.strftime("%A")
    data_str = agora.strftime("%d/%m")
    
    dias_pt = {"Monday": "segunda-feira", "Tuesday": "terça-feira", "Wednesday": "quarta-feira", "Thursday": "quinta-feira", "Friday": "sexta-feira", "Saturday": "sábado", "Sunday": "domingo"}
    dia_pt = dias_pt.get(dia_semana, dia_semana)
    
    eh_feriado = data_str in FERIADOS_FIXOS or data_str in FERIADOS_2027
    
    if eh_feriado:
        return f"[CONTEXTO ATUAL]: Hoje é {dia_pt}, {data_str}, e é FERIADO NACIONAL. A loja está FECHADA."
    elif dia_pt in ["sábado", "domingo"]:
        return f"[CONTEXTO ATUAL]: Hoje é {dia_pt}, {data_str}. A loja está FECHADA para logística e garantias. (Atenção: Para ASSISTÊNCIA TÉCNICA, pode haver agendamento especial de emergência, consulte a equipe)."
    else:
        return f"[CONTEXTO ATUAL]: Hoje é {dia_pt}, {data_str}, DIA ÚTIL. A loja está ABERTA."

def esta_no_horario_comercial(agora):
    """Verifica se está dentro do horário de atendimento humano (08h às 18h)"""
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

def baixar_midia(message_id, number="", url_whatsapp=""):
    """Tenta baixar mídia direto do WhatsApp ou pela Evolution API"""
    try:
        # Método 1: Baixar direto da URL do WhatsApp (se tiver)
        if url_whatsapp:
            print(f"[MÍDIA] Tentando baixar direto do WhatsApp...")
            headers_whats = {"User-Agent": "WhatsApp/2.23.24.76"}
            response = requests.get(url_whatsapp, headers=headers_whats, timeout=30)
            if response.status_code == 200:
                b64 = base64.b64encode(response.content).decode("utf-8")
                print(f"[MÍDIA] Sucesso via WhatsApp direto! {len(b64)} chars")
                return b64, "audio/ogg; codecs=opus"
            else:
                print(f"[MÍDIA] WhatsApp direto falhou: {response.status_code}")
        
        # Método 2: Evolution API /message/base64
        print(f"[MÍDIA] Tentando Evolution API base64...")
        url = f"{EVOLUTION_API_URL}/message/base64/{INSTANCE}"
        headers = {"apikey": API_KEY, "Content-Type": "application/json"}
        data = {"id": message_id}
        if number:
            data["number"] = number
        response = requests.post(url, json=data, headers=headers, timeout=30)
        if response.status_code == 200:
            resultado = response.json()
            b64 = resultado.get("base64", "")
            if b64:
                print(f"[MÍDIA] Sucesso via Evolution API!")
                return b64, "audio/ogg; codecs=opus"
        
        print(f"[MÍDIA] Todos os métodos falharam")
        return None, None
    except Exception as e:
        print(f"[MÍDIA ERRO] {e}")
        return None, None

def transcrever_audio(base64_audio, mime_type):
    """Envia o áudio pro Gemini e retorna a transcrição"""
    if not GEMINI_API_KEY or not base64_audio:
        return None
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "systemInstruction": {"parts": [{"text": TRANSCREVE_PROMPT}]},
        "contents": [{
            "role": "user",
            "parts": [{
                "inline_data": {
                    "mime_type": mime_type,
                    "data": base64_audio
                }
            }]
        }]
    }
    try:
        r = requests.post(url, json=payload, timeout=60)
        if r.status_code == 200:
            data = r.json()
            texto = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            if "[NÃO_ENTENDI]" in texto.upper():
                return None
            return texto
        else:
            print(f"[TRANSCRIÇÃO ERRO] {r.status_code}: {r.text[:200]}")
            return None
    except Exception as e:
        print(f"[TRANSCRIÇÃO ERRO] {e}")
        return None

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
    send_message(number, "Recebido! ✅\nVou direcionar seu contato para a *gerência* responsável pela Garantia Estendida. Um momento, por favor! 🙂")
    aviso = (f"🔔 *CONTATO DA SEGURADORA/PARCEIRA (SIS)*\n\n"
             f"📱 Número: {number}\n"
             f"💬 Mensagem: {contexto}\n\n"
             f"⚠️ Possível direcionamento de atendimento de *Garantia Estendida*. Verifique com a seguradora e confirme o encaminhamento.")
    send_message(NUMERO_GERENCIA, aviso)

def transferir_para_equipe(number, contexto, tipo, urgente=False):
    msg_cliente = "Ok! Vou encaminhar seu contato. ⚠️ *Atenção:* Devido à demanda, nossa resposta pode não ser imediata. Agradecemos a compreensão! 🙂\n\nPara voltar ao menu, digite *0*."
    send_message(number, msg_cliente)
    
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

def extrair_texto(msg_type, message, msg_id=""):
    if msg_type == "conversation":
        return message.get("conversation", "")
    elif msg_type == "extendedTextMessage":
        return message.get("extendedTextMessage", {}).get("text", "")
    elif msg_type == "imageMessage":
        return message.get("imageMessage", {}).get("caption", "")
    elif msg_type == "documentMessage":
        return message.get("documentMessage", {}).get("caption", "")
    elif msg_type in ["audioMessage", "pttMessage"]:
        # Retorna marcador com o ID da mensagem para baixar depois
        return f"[AUDIO:{msg_id}]"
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
                    "Olá! Nosso horário é de *segunda a sexta*, das *08:00 às 18:00*.\n\n"
                    "No momento estamos fora do nosso horário de atendimento. 🌙\n\n"
                    "Mas pode deixar seu recado ou adiantar o assunto aqui! Assim que a equipe retornar, a gente já entra em contato.\n\n"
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

def processar_audio(msg_id, number, url_whatsapp=""):
    """Baixa o áudio, transcreve e processa como texto"""
    print(f"[ÁUDIO] Baixando mídia {msg_id} para {number}...")
    b64, mime = baixar_midia(msg_id, number, url_whatsapp)
    if not b64:
        send_message(number,
            "Olá! Desculpas, mas não consegui baixar o áudio. 🎙️\n\n"
            "Por favor, digite sua dúvida ou escolha uma opção do menu abaixo:\n\n"
            "*1* - Assistência Técnica\n"
            "*2* - Logística\n"
            "*3* - Garantia estendida\n"
            "*4* - Falar com atendente\n\n"
            "👉 *Responda com o número da opção desejada.*")
        return
    
    print(f"[ÁUDIO] Transcrevendo via Gemini...")
    transcricao = transcrever_audio(b64, mime)
    if not transcricao:
        send_message(number,
            "Olá! Desculpas, mas não consegui entender o áudio. 🎙️\n\n"
            "Por favor, digite sua dúvida ou escolha uma opção do menu abaixo:\n\n"
            "*1* - Assistência Técnica\n"
            "*2* - Logística\n"
            "*3* - Garantia estendida\n"
            "*4* - Falar com atendente\n\n"
            "👉 *Responda com o número da opção desejada.*")
        return
    
    print(f"[ÁUDIO] Transcrição: '{transcricao}'")
    # Processa a transcrição como se fosse texto digitado
    responder(transcricao, number)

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
        
        # DEBUG: mostra quantas mensagens vieram
        print(f"[DEBUG] API retornou {len(mensagens)} mensagens")
        if mensagens:
            print(f"[DEBUG] Primeira msg: {mensagens[0]}")

        for msg in mensagens:
            msg_id = msg.get("key", {}).get("id") or msg.get("id")
            key = msg.get("key", {})
            from_me = key.get("fromMe", False)
            msg_type = msg.get("messageType", "")
            message = msg.get("message", {})
            # Tenta múltiplos campos pra pegar o número
            remote_jid = key.get("remoteJidAlt", "") or key.get("remoteJid", "")
            number = remote_jid.split("@")[0] if remote_jid else ""
            ts = msg.get("messageTimestamp", 0)

            conversation = extrair_texto(msg_type, message, msg_id)

            if not number: 
                print(f"[DEBUG] Sem número! remoteJidAlt='{remote_jid_alt}'")
                continue
            if number == numero_loja: continue

            if from_me and msg_type in ["conversation", "extendedTextMessage"] and (agora - ts) < 120:
                pausado_ate[number] = agora + 300
                print(f"[MODO HUMANO] Bot pausado para {number} por 5 min.")
                continue

            if number in pausado_ate and agora < pausado_ate[number]: continue

            if (not from_me) and conversation:
                if (agora - ts) < 300 and msg_id not in mensagens_processadas:
                    mensagens_processadas.add(msg_id)
                    print(f"[NOVA MSG] De {number} ({msg_type}): {conversation}")
                    
                if conversation.startswith("[AUDIO:"):
                        audio_id = conversation.replace("[AUDIO:", "").replace("]", "")
                        # Pega a URL do áudio direto do WhatsApp
                        url_whats = message.get("audioMessage", {}).get("url", "")
                        processar_audio(audio_id, number, url_whats)
                    else:
                        responder(conversation, number)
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
    return "Bot Sil Informática - Online (Menus + Modo Humano + IA Gemini + Áudio + Feriados 2027 + FAQ)"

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
