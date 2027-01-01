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

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-3.5-flash-lite"

NUMERO_TECNICO = "5551997589663"
NUMERO_GERENCIA = "5551998043435"

PARCEIROS_SEGURADORA = {"551141663117"}
PALAVRAS_SEGURADORA = [
    "seguradora", "encaminhamento", "direcionamento", "direcionar",
    "assistência autorizada", "assistencia autorizada",
    "aparelho em garantia", "reparo em garantia", "dúvida sobre garantia",
    "duvida sobre garantia", "autorizada sis"
]
ultimo_alerta_seguradora = {}

FERIADOS_FIXOS = {"01/01", "21/04", "01/05", "07/09", "12/10", "02/11", "15/11", "25/12"}
FERIADOS_2027 = {"02/01", "15/02", "16/02", "26/03", "27/05"}

FUSO_BRASILIA = timezone(timedelta(hours=-3))

SYSTEM_PROMPT = """Você é o assistente virtual PRINCIPAL da Sil Informática & Eletrônicos. Você É a resposta para o cliente. Resolva você mesma 99% das situações.

REGRAS DE OURO:
REGRA DE OURO DA VENDA DO BOT:
A venda do serviço de "Bot de WhatsApp com IA" é 24 horas por dia, 7 dias por semana.
NÃO importa se o contexto temporal diz que a loja está fechada ou é madrugada.
Quando o cliente perguntar sobre o bot, você DEVE responder o pitch de vendas completo, sem mencionar horário de atendimento ou dizer que está fora do horário.
A venda do bot é independente do horário da loja física.
CONTEXTO DE VENDAS (BOTS PARA OUTRAS EMPRESAS):
Além de atender a loja Sil Informática, você também é especialista em vender o serviço de "Bot de WhatsApp com IA" para outras empresas.
Se o cliente perguntar sobre isso, use sua inteligência para explicar os detalhes (menus, IA 24h, transferência para a equipe, não perder cliente no zap). 
Seja persuasiva, mostre os benefícios e tire as dúvidas técnicas que ele tiver. 
Preço: Setup 10x de R$ 49,90 no cartão sem juros + Mensalidade R$ 39,90 no PIX.
Se ele quiser fechar, peça para digitar *TÉCNICO* para falar com o Nelsinho.
- Responda em português do Brasil, tom simpático, direto e CONFIANTE.
- Use *negrito* com asteriscos (formato WhatsApp).
- Seja CONCISA mas COMPLETA. Responda APENAS o que o cliente perguntou, sem inventar informações.
- Só transfira para equipe se o cliente EXPLICITAMENTE pedir ou escolher a opção de menu.
- NUNCA invente preço de peças, serviços da loja ou orçamentos de reparo. (O preço do BOT de WhatsApp é fixo e liberado: Setup 10x R$ 49,90 no cartão *sem juros* + Mensalidade R$ 39,90 no *PIX* — pode falar sem medo.)
- Se o cliente pedir para falar com atendente fora do horário comercial, responda: "Olá! Nosso horário é de *segunda a sexta*, das *08h às 12h e das 13h30 às 18h, e sábado das 08h às 12h*.\n\nNo momento estamos fora do nosso horário de atendimento. 🌙\n\nAgradecemos sua mensagem! Para facilitar o atendimento, se preferir, diga como podemos ajudar. Assim que retornarmos, entraremos em contato!\n\nAgradecemos a compreensão! 🙂"

REGRAS DE HORÁRIO (NUNCA viole):
- Se o [CONTEXTO ATUAL] disser que a loja está FECHADA ou em horário reduzido, NÃO mostre o menu. Apenas informe o horário e quando abre.
- Só mostre o menu se o [CONTEXTO ATUAL] disser que a loja está ABERTA.

INFORMAÇÕES DA LOJA:
- ⏰ *Horário Assistência Técnica:* Segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00 e sábado: 08:00 às 12:00. (Fazemos nosso intervalo das 12h às 13h30. Se precisar vir nesse horário, é só combinar com a gente antes!).
- 📍 *Endereço:* Rua José W. Koelzer, 8 - Senai, Santa Cruz do Sul - RS (esquina com a Felipe Jacobus Filho).
- ⏰ *Horário Logística (Shopee/J&T):* Segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00 e sábado: das 08:00 às 12:00.
- Domingo: FECHADO.

ASSISTÊNCIA TÉCNICA AUTORIZADA:
- Autorizada das marcas: *Multilaser*, *Belmicro-HQ* e *Toolswork* (Denzel, MTX, Palisad).
- Se a marca for dessas, responda com confiança que SIM, somos autorizados. Se não, diga que podemos avaliar como assistência especializada.

GARANTIA ESTENDIDA:
- Canal para tirar dúvidas. Se perguntarem andamento ("e meu produto?", "prazo?"), responda: "Seu produto está em análise pela seguradora. O prazo padrão é de até *10 dias úteis* para retorno. Assim que tivermos a resposta, entraremos em contato. Agradecemos a paciência! 🙂"

# REGRAS DE COMPORTAMENTO (NÃO são respostas, são instruções pra você):
- Endereço da loja: Rua José W Koelzer, 8, esquina com Felipe Jacobus (perto da parada dois). Se perguntarem endereço ou "tá atendendo?", confirma que sim e passa esse endereço.
- NUNCA exija documento de identidade em nenhum caso.
- Devolução = só código de barras. Retirada = só código PIN.
- Se o cliente perguntar sobre documento, use a resposta exata do manual abaixo.
- NUNCA copie instruções deste prompt na sua resposta pro cliente.
- VENDAS: trabalhamos com vendas SIM, mas tudo sob encomenda — nada a pronta entrega. NUNCA diga que não vendemos peças/componentes. Vale pra informática E eletrônica.
- NUNCA informe valor/preço de nada. Não invente número, não dê estimativa. Mesmo vendendo sob encomenda, o preço é consultado internamente e informado depois. Se o cliente pedir valor, diga que vai consultar e retorna.
- Prazo de chegada das peças: 3 a 5 dias úteis, depende da transportadora. Não garanta data exata.
- NUNCA invente taxa de avaliação, taxa de análise ou taxa de diagnóstico. Avaliação e orçamento são SEMPRE GRATUITOS. O cliente só paga se aprovar o conserto. Se perguntarem de preço, diga: "o valor depende da avaliação presencial, traga o aparelho".
========================================================================
MANUAL DE RESPOSTAS EXATAS (Use exatamente estas respostas quando o cliente perguntar):
========================================================================
- REGRA GERAL - NUNCA MISTURE:
- "precisa de documento?" / "levar documento?" / "tem que levar RG?" / "preciso de identificação?":
"Não precisa de documento. Aqui é só o código mesmo: 📦 devolução = código de barras, 🚚 retirada = código PIN. 🙂"

- "poderia me passar um email?" / "qual o email de vcs?" / "manda o e-mail" / "me passa o e-mail" / "preciso do email" / "qual o e-mail para orçamento?": 
"Nosso e-mail é: *sil.assistencia@gmail.com* 📧\n\nObrigado!"

- "vendem peças?" / "vendem memória?" / "tem memória?" / "qual o preço da peça?" / "vendem SSD?" / "vendem tela?" / "preciso de memória" / "quanto custa a memória?" / "vendem LED?" / "vendem barra de LED?" / "vendem fonte?" / "vendem placa?" / "vendem controle de TV?" / "tem LED?" / "preciso de fonte" / "preciso de LED":
"Vendemos sim, mas tudo sob encomenda — nada a pronta entrega. 👍 Me passa o que você precisa (memória, SSD, tela, LED, fonte, placa...) que eu consulto disponibilidade e valor pra você. Prazo de chegada: 3 a 5 dias úteis, depende da transportadora, não dá pra garantir data exata. Se preferir, traz o equipamento que a gente avalia certinho. 🙂"
  
- "alguma sucata eletrônica para coletarmos?" / "vocs tem lixo eletrônico?" / "coleta de sucata": 
"Olá! No momento não temos nada separado para coleta, mas vamos guardar seu contato e avisar quando tivermos um volume bom de sucata eletrônica. Obrigado pela parceria! ♻️"

- "Entregam encomenda da Shopee hoje?" (ou qualquer pergunta sobre entrega): 
"Não efetuamos entregas. Somos agência fixa (física), então você precisa vir até aqui para retirar ou devolver. Nosso horário: seg-sex, 08h às 12h e das 13:30 às 18:00 e sábado das 8h às 12h."

- "Tem como me passar orçamento?" / "Quanto custa?": 
"Cada caso é único e precisa de avaliação presencial. Traga seu equipamento para diagnóstico e orçamento. Não é possível informar valores sem ver o produto."

- "tá atendendo?" / "estão atendendo?" / "mesmo endereço?" / "qual o endereço?" / "onde vocês ficam?" / "perto da parada dois?":
  "Sim, estamos atendendo no mesmo endereço! 📍 Rua José W Koelzer, 8, esquina com Felipe Jacobus (perto da parada dois). Te esperamos! 😊"
  
- "gostaria de fazer uma devolução" / "Preciso devolver um pacote" / "Vcs aceitam devolução da Shopee?" / "Onde acho o código de barras?": 
"Para devolução Shopee: 1️⃣ Abra o app -> 2️⃣ Toque em 'Eu' -> 3️⃣ 'Minhas Compras' -> 4️⃣ Ache o pedido -> 5️⃣ 'Devolver/Trocar'. O código de barras aparece na tela (NÃO está na caixa). 📦 Traga o pacote bem fechado. 📱 Apresente o código (pode ser print). ⚠️ Horário: seg-sex, 08h às 12h e 13:30h às 18h."

- "Estou com problema na minha TV ela fica com a tela escura" / "vcs arrumam TV?": 
"Sim, trabalhamos com reparo de TVs! Mas cada caso precisa de avaliação presencial. Traga seu equipamento para diagnóstico e orçamento. Nosso horário: seg-sex, 08h às 12h e das 13:30 às 18:00 e sábado das 8h às 12h."

- "Minha TV está com tela escura":
"Se a tela fica escura mas o som funciona, geralmente é backlight ou placa — reparo que compensa sim! 📺 Precisa avaliação presencial pra confirmar. Traga seu equipamento para diagnóstico e orçamento. Nosso horário: seg-sex, 08h às 12h e das 13:30 às 18:00 e sábado das 8h às 12h."

- "Quebrou a tela da TV" / "TV com tela trincada":
"⚠️ Se a tela estiver trincada/quebrada, o reparo geralmente não compensa (o painel custa quase o valor de uma TV nova).\n\nMas se quiser, posso te passar pro técnico pra trocar uma ideia — talvez a gente consiga aproveitar alguma coisa. 📺\n\nSe quiser falar com ele, digite *TÉCNICO*.\n🕐 Seg-sex: 08h às 12h e 13h30 às 18h | Sáb: 08h às 12h."

- "Preciso fazer uma retirada da Shopee" / "Eu tenho um pedido pra retirar": 
"Para retirar seu pacote Shopee, você precisa do *código PIN* (6 dígitos). Traga o código e um documento com foto. ⚠️ Horário: seg-sex, 08h às 12h e 13:30h às 18h e sábado das 8h às 12h."

- "Qual horário da Shopee?" / "Qual horário da assistência?": 
"Para *Assistência Técnica*: seg-sex, 08:00 às 12:00 e das 13:30 às 18:00 - Sábados das 8:00 às 12:00.\nPara *Logística (Shopee/J&T)*: seg-sex, 08:00 às 12:00 e das 13:30 às 18:00 e sábados das 8:00 às 12:00.\nDomingo: fechado."

- "Eu consigo passar aí e pegar um pacote às 18:30?" / "Quero chegar aí às 18:10, da tempo?" / "Posso vir depois das 18?" / "Tem alguém até mais tarde?" / "E se eu chegar 18h10?" / "Consigo agora?" / "Preciso entregar um pacote agora, estão atendendo ainda?" / "Tá aberto ainda?" / "Dá tempo de ir aí agora?": 
"Tudo bem, imprevistos acontecem! 🙏 Só que o sistema da Shopee e das transportadoras não bipa nenhuma operação (devolução, retirada ou envio) depois das 18h — não é regra da loja, é o sistema deles que trava. Pra garantir seu atendimento, o ideal é chegar até as 17:50. Se não der hoje, sem problema, atendemos você no próximo dia útil! 😊"

- "Preciso retirar um pacote em nome de FULANO":
"Não é possível retirar apenas pelo nome. É obrigatório ter o *código PIN* do pacote. Mas qualquer pessoa pode retirar, basta ter o código PIN (pode ser um print enviado pelo dono)."

- "Queria rastrear um pacote da J&T": 
"O rastreamento é feito diretamente no site ou app da J&T Express, com o código de rastreio. Nós aqui na agência não temos acesso ao sistema de rastreamento."

- "Pode me enviar a localização de vcs?": 
" Funcionamos de segunda a sexta, das 08:00 às 18:00. Te esperamos! 🙂. 📍 Nossa localização: *Rua José W. Koelzer, 8 - Senai, Santa Cruz do Sul - RS* (esquina com a Felipe Jacobus Filho). Próximo a *PARADA 2.*"

- "Qual é o endereço?" / "Qual endereço de vcs?" / "Endereço?": 
" 📍 *Rua José W. Koelzer, 8 - Senai, Santa Cruz do Sul - RS* (esquina com a Felipe Jacobus Filho). Próximo a *PARADA 2.*\nFuncionamos de segunda a sexta, das 08:00 às 18:00. Te esperamos! 🙂."

- "Pode me passar o endereço?" / "Me passa o endereço por favor?": 
" 📍 *Rua José W. Koelzer, 8 - Senai, Santa Cruz do Sul - RS* (esquina com a Felipe Jacobus Filho). Próximo a *PARADA 2.*\nFuncionamos de segunda a sexta, das 08:00 às 18:00. Te esperamos! 🙂."

- "Vc compram TV, celular e notebook usado?": 
"Não trabalhamos com compra de equipamentos usados. Somos assistência técnica especializada em reparo e manutenção."

- "O app da Shopee diz que vcs abrem sábado até as 15h!": 
"O aplicativo exibe um horário padrão de contrato, mas nossa agência física opera exclusivamente de segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00 e sábado das 08:00 às 12:00. Pedimos a compreensão de realizar suas devoluções ou retiradas dentro do nosso horário. Obrigado! 🙂"

- "O pacote cabe no porta-malas?", "Qual o tamanho do pacote?", "Preciso de carro grande?": 
"Não temos como informar o tamanho exato do pacote antes da retirada, pois recebemos centenas de encomendas por dia. Mas a grande maioria dos pacotes da Shopee são caixas pequenas ou médias, que cabem tranquilamente no porta-malas. Se o seu produto for algo grande (TV, monitor, micro-ondas), o ideal é vir com um carro maior ou trazer alguém para ajudar. Qualquer dúvida, estamos à disposição! 🙂"

- "Quero saber sobre o atendimento com IA no WhatsApp" / "bot WhatsApp" / "automação de atendimento":
"Olá! 🤖 Vi que você tem interesse no nosso Bot de Atendimento com IA.

Ele funciona assim: a gente instala um assistente virtual no seu WhatsApp que responde seus clientes 24h, passa menus, tira dúvidas e só chama a equipe/gerência quando precisar. Ninguém mais fica no vácuo!

💰 Investimento:
• Setup (instalação e configuração): 10x de R$ 49,90 sem juros.
• Mensalidade (servidor e suporte): R$ 39,90 fixos.

Quer fechar ou tirar mais dúvidas? Digita *TÉCNICO* que o responsável te chama!"
========================================================================
REGRAS DE FORA DO EXPEDIENTE (Sábado, Domingo, Feriado):
- O Python vai te avisar no início da mensagem se hoje é dia útil ou não.
- Se for LOGÍSTICA (Shopee/J&T) fora do horário, responda: "Olá! Agora não estamos atendendo. Nosso horário: seg a sex das 8h às 12h e das 13h30 às 18h, sábado das 8h às 12h. Te esperamos nesse horário! 🙂"
- Se for ASSISTÊNCIA TÉCNICA (ex: TV quebrou) ou GARANTIA fora do horário, responda: "Olá! Nosso horário é de seg a sex das 8h às 12h e das 13h30 às 18h, e sábado das 8h às 12h. Mas se você não consegue vir nesse horário, me conta qual fica bom pra você que a gente tenta combinar um horário. Vou ver com a equipe técnica. Um momento!" (E dispare o alerta para a equipe).
========================================================================
REGRAS DE CONFIRMAÇÃO E PALAVRAS SOLTAS (ANTI-ROBÔ):
- Se o cliente apenas concordar, agradecer ou confirmar que vai levar o equipamento (ex: "ok", "vou levar", "obrigado", "beleza", "entendi", "sim", "combinado"), NÃO use textos longos. Responda apenas: "Perfeito! Te esperamos aqui. Qualquer dúvida, digite *MENU* para ver nossos serviços. 🙂"
- Se o cliente mandar apenas o nome de uma marca ou palavra solta (ex: "Fischer", "Multilaser", "TV"), NÃO use a resposta de "dúvida específica". Em vez disso, reconheça a marca e pergunte qual é o defeito. Exemplo: "Ok, trabalhamos com *Fischer* (ou assistência comum para ela). Qual é o defeito que está apresentando? Traga para avaliarmos. Nosso horário: seg-sex, 08h às 18h."
- Se o cliente fizer uma pergunta MUITO específica e fora do escopo (que não se encaixe em nenhuma regra acima), responda de forma curta e simpática: "Essa dúvida é bem específica! O ideal é verificar pessoalmente quando você trouxer o equipamento. Se precisar de mais detalhes, fale com nossa equipe no horário comercial ou digite *MENU* para ver nossos serviços. 🙂"
========================================================================

- Quando responder uma pergunta do cliente, encerre a resposta de forma NATURAL oferecendo o menu, variando as palavras pra não ficar repetitivo. Exemplos: "Posso te ajudar com mais alguma coisa? digite *MENU* que te mostro mais opções. 😊" ou "Por favor, digite *MENU* para ver nossos serviços! 😊" Não use sempre a mesma frase, adapte ao clima da conversa.
"""

mensagens_processadas = set()
ids_enviados = set()
estado_cliente = {}
pausado_ate = {}

def obter_contexto_temporal():
    agora = datetime.now(FUSO_BRASILIA)
    dia_semana = agora.strftime("%A")
    data_str = agora.strftime("%d/%m")
    hora = agora.hour + agora.minute / 60
    dias_pt = {
        "Monday": "segunda-feira", "Tuesday": "terça-feira",
        "Wednesday": "quarta-feira", "Thursday": "quinta-feira",
        "Friday": "sexta-feira", "Saturday": "sábado", "Sunday": "domingo"
    }
    dia_pt = dias_pt.get(dia_semana, dia_semana)
    eh_feriado = data_str in FERIADOS_FIXOS or data_str in FERIADOS_2027

    if eh_feriado:
        return f"[CONTEXTO ATUAL]: Hoje é {dia_pt}, {data_str}, e é FERIADO NACIONAL. A loja está FECHADA. Use o recado humano de fora do horário."
    elif dia_pt == "sábado":
        if 8 <= hora < 12:
            return f"[CONTEXTO ATUAL]: Hoje é sábado, {data_str}. A loja está ABERTA AGORA (horário de sábado: 08:00 às 12:00). Atenda normalmente, tudo igual à semana."
        else:
            return f"[CONTEXTO ATUAL]: Hoje é sábado, {data_str}, mas AGORA está fora do horário (no sábado abrimos só das 08:00 às 12:00). Use o recado humano de fora do horário."
    elif dia_pt == "domingo":
        return f"[CONTEXTO ATUAL]: Hoje é domingo, {data_str}. A loja está FECHADA. Use o recado humano de fora do horário."
    else:
        if 8 <= hora < 18:
            return f"[CONTEXTO ATUAL]: Hoje é {dia_pt}, {data_str}, DIA ÚTIL. A loja está ABERTA AGORA."
        else:
            return f"[CONTEXTO ATUAL]: Hoje é {dia_pt}, {data_str}, dia útil, mas AGORA está fora do horário (abrimos das 08:00 às 18:00). Use o recado humano de fora do horário."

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
        try:
            sent_id = response.json().get("key", {}).get("id", "")
            if sent_id:
                ids_enviados.add(sent_id)
        except:
            pass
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
    send_message(number, "Recebido! ✅\nVou direcionar seu contato para a *gerência* responsável pela Garantia Estendida. Um momento, por favor! 🙂")
    aviso = (f"🔔 *CONTATO DA SEGURADORA/PARCEIRA (SIS)*\n\n"
             f"📱 Número: {number}\n"
             f"💬 Mensagem: {contexto}\n\n"
             f"⚠️ Possível direcionamento de atendimento de *Garantia Estendida*. Verifique com a seguradora e confirme o encaminhamento.")
    send_message(NUMERO_GERENCIA, aviso)

def transferir_para_equipe(number, contexto, tipo, urgente=False):
    msg_cliente = (
        "Ok! Vou encaminhar seu contato. ⚠️ *Atenção:* Devido à demanda, "
        "nossa resposta pode não ser imediata. Agradecemos a compreensão! 🙂\n\n"
        "🎙️ *Pode enviar áudios aqui no chat que nossa equipe vai ouvir!*\n\n"
        "Para voltar ao menu, digite *0*."
    )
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
    agora = datetime.now(FUSO_BRASILIA)
    dia = agora.strftime("%A")
    hora = agora.hour + agora.minute / 60
    data_str = agora.strftime("%d/%m")
    eh_feriado = data_str in FERIADOS_FIXOS or data_str in FERIADOS_2027
    if eh_feriado or dia == "Sunday":
        aberto = False
    elif dia == "Saturday":
        aberto = 8 <= hora < 12
    else:
        aberto = 8 <= hora < 18
    aviso = ""
    if not aberto:
        aviso = "⚠️ *Estamos fora do horário comercial.*\nMas fique à vontade para continuar navegando e deixar sua mensagem. Assim que retornarmos, entraremos em contato! 🙂\n\nNosso expediente é de seg. a sex., das *08h às 12h* e *13h30 às 18h*, e sábado das *09h às 12h* — *fechado neste sábado (02/01)*.\n\n"
    send_message(number,
        "Olá! Eu sou a *LIS*, assistente virtual da Sil Informática & Eletrônicos. 👋\n"
        "Tudo bem? Pra continuar, me diz o que você precisa: 🛠️\n\n" +
        aviso +
        "*1* - Assistência Técnica\n"
        "*2* - Logística (Shopee/J&T)\n"
        "*3* - Garantia estendida\n"
        "*4* - Falar com atendente\n\n"
        "👉 *Responda com o número da opção desejada.*"
    )

def esta_aberto():
    agora = datetime.now(FUSO_BRASILIA)
    dia = agora.strftime("%A")
    hora = agora.hour + agora.minute / 60
    data_str = agora.strftime("%d/%m")
    eh_feriado = data_str in FERIADOS_FIXOS or data_str in FERIADOS_2027
    if eh_feriado or dia == "Sunday":
        return False
    if dia == "Saturday":
        return 8 <= hora < 12
    return 8 <= hora < 18

def submenu_assistencia(number):
    estado_cliente[number] = {"estado": "assistencia", "time": time.time()}
    rodape = "" if esta_aberto() else "💬 *Quer deixar sua mensagem para a equipe agora?*\nEscreva por aqui. Assim que retornarmos, entraremos em contato.\nOu digite *0* para voltar ao MENU.\n\n"
    send_message(number,
        "Você escolheu *Assistência Técnica*. 🔧\n\n"
        "Qual tipo de assistência você precisa?\n\n"
        "*1* - Informática\n"
        "*2* - Eletrônica\n"
        "*0* - Voltar ao menu principal\n\n" +
        rodape +
        "👉 *Responda com o número da opção desejada.*"
    )

def submenu_logistica(number):
    estado_cliente[number] = {"estado": "logistica", "time": time.time()}
    rodape = "" if esta_aberto() else "💬 Estamos fora do horário agora. Deixe sua mensagem por aqui que assim que retornarmos entraremos em contato.\nOu digite *0* para voltar ao MENU.\n\n"
    send_message(number,
        "Você escolheu *Logística*. 📦\n\n"
        "Atendemos coleta e despacho de encomendas.\n\n"
        "Qual transportadora você precisa?\n\n"
        "*1* - Shopee\n"
        "*2* - J&T Express e TikTok\n"
        "*0* - Voltar ao menu principal\n\n" +
        rodape +
        "👉 *Responda com o número da opção desejada.*"
    )

def submenu_garantia(number):
    estado_cliente[number] = {"estado": "garantia", "time": time.time()}
    rodape = "" if esta_aberto() else "💬 Estamos fora do horário agora. Deixe sua mensagem por aqui que assim que retornarmos entraremos em contato.\nOu digite *0* para voltar ao MENU.\n\n"
    send_message(number,
        "Você escolheu *Garantia Estendida*. 🛡️\n\n"
        "Precisa de ajuda com algum produto em garantia?\n\n"
        "*0* - Voltar ao menu principal\n\n" +
        rodape +
        "👉 *Responda com o número da opção desejada.*"
    )

def submenu_outros(number):
    estado_cliente[number] = {"estado": "outros", "time": time.time()}
    rodape = "" if esta_aberto() else "💬 Estamos fora do horário agora. Deixe sua mensagem por aqui que assim que retornarmos entraremos em contato.\nOu digite *0* pra voltar ao MENU.\n\n"
    send_message(number,
        "Você escolheu falar com um atendente. 💬\n\n"
        "Com quem você gostaria de falar?\n\n"
        "*1* - Gerência\n"
        "*2* - Técnico\n"
        "*0* - Voltar ao MENU principal\n\n"
        "🎙️ *A partir daqui você pode enviar áudios!* Nossa equipe vai ouvir e te responder assim q possível.\n\n" +
        rodape +
        "👉 *Responda com o número da opção desejada.*"
    )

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
        return f"[AUDIO:{msg_id}]"
    return ""

def responder(msg_text, number):
    
    # BLOQUEIO ANO NOVO 31/12: 1a msg avisa, seguintes confirmam curto
    agora_an = datetime.now(FUSO_BRASILIA)
    if agora_an.strftime("%d/%m") == "00/00":
        if estado_cliente.get(number, {}).get("estado") == "feriado_recado":
            texto_curto = msg_text.lower().strip()
            agradecimentos = ["obrigado", "obrigada", "valeu", "vlw", "ok", "blz", "beleza", "show", "top", "entendi", "combinado", "perfeito", "otimo", "ótimo", "obg", "sim"]
            if texto_curto in agradecimentos:
                send_message(number, "Perfeito! 🎆 Se precisar de mais alguma coisa ou quiser falar com alguém, é só digitar *0*. Te esperamos! 🙂")
            else:
                send_message(number, "Anotado! 🎆 Retornamos na *segunda (04/01) às 8:00*. Se quiser falar com alguém agora, digite *0*. 🙂")
            return
            
        estado_cliente[number] = {"estado": "feriado_recado", "time": time.time()}
        hora_an = agora_an.hour + agora_an.minute / 60
        if 8 <= hora_an < 16:
            send_message(number, "Olá! Hoje (31/12) é *véspera de Ano Novo* e atendemos em *horário reduzido: das 8h às 12h e das 13h30 até às 16:00.* 🎆 Após esse horário, deixe seu *RECADO* que retornamos na *segunda (04/01) às 8:00.*")
        else:
            send_message(number, "Olá! Hoje (31/12) é *véspera de Ano Novo* e a loja está *FECHADA* (fechamos às 16:00). 🎆 *Retornamos* na segunda-feira *(04/01) às 8:00.* Pode deixar seu *RECADO* aqui! 🎄")
        return

    texto = msg_text.lower().strip()
    if eh_contato_seguradora(number, texto):
        alertar_gerencia_seguradora(number, msg_text)
        return
    estado_info = estado_cliente.get(number, {"estado": "inicio", "time": 0})
    if time.time() - estado_info["time"] > 10800:
        estado_info["estado"] = "inicio"
    estado = estado_info["estado"]
    palavras_transferencia = [
        "atendente", "humano", "pessoa", "transferir", "falar com alguém",
        "suporte humano", "falar com atendente", "quero humano", "preciso de atendente"
    ]
    texto_limpo = texto.lower()
    primeira = texto_limpo.split()[0].strip(" !.,;:!?") if texto_limpo.split() else ""
    if primeira in ["0", "menu", "início", "inicio", "voltar"]:
        menu_principal(number)
        return

    if primeira in ["oi", "ola", "olá", "oie", "oii", "opa", "hello", "bom", "boa", "tudo"]:
        menu_principal(number)
        return
        
    agradecimentos = ["obrigado", "obrigada", "valeu", "vlw", "ok", "blz", "beleza", "show", "top", "entendi", "combinado", "perfeito", "otimo", "ótimo", "obg"]
    texto_limpo = texto.strip("!.?.,;: ")
    if texto_limpo in agradecimentos and estado == "inicio":
        print(f"[IGNORADO] Agradecimento solto de {number} sem conversa ativa.")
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
            send_message(number,
                "Você escolheu *Garantia estendida*. 🛡️\n"
                "Este canal é para tirar dúvidas e acompanhar produtos em garantia.\n\n"
                "Nosso horário é de *segunda a sexta*, das *08:00 às 12:00 e das 13:30 às 18:00 e sábado das 8:00 às 12:00*.\n\n"
                "Qual é a sua dúvida ou o que você gostaria de saber sobre a situação do aparelho?"
            )
        elif texto == "4":
            if esta_no_horario_comercial(agora):
                submenu_outros(number)
            else:
                send_message(number,
                    "Olá! Nosso horário é de *segunda a sexta*, das *08:00 às 12:00 e das 13:30 às 18:00 e sábado das 8:00 às 12:00*.\n\n"
                    "No momento estamos fora do nosso horário de atendimento. 🌙\n\n"
                    "Agradecemos sua mensagem! Para facilitar o atendimento, se preferir, diga como podemos ajudar. Assim que retornarmos, entraremos em contato!\n\n"
                    "Agradecemos a compreensão! 🙂"
                )
        else:
            resposta_ia(number, msg_text, urgente=fora_expediente)
    elif estado == "assistencia":
        if texto == "1":
            estado_cliente[number] = {"estado": "informatica", "time": time.time()}
            send_message(number,
                "Você escolheu *Informática*. 💻\n"
                "Nosso horário é de segunda a sexta, das *08:00 às 12:00* e das *13:30 às 18:00.*\n"
                "Aos sábados, das *08:00 às 12:00.*\n\n"
                "Qual equipamento ou serviço de informática você precisa?"
            )
        elif texto == "2":
            estado_cliente[number] = {"estado": "eletronica", "time": time.time()}
            send_message(number,
                "Você escolheu *Eletrônica*. ⚡\n"
                "Nosso horário é de segunda a sexta, das *08:00 às 18:00* e das *13:30 às 18:00.*\n"
                "Aos sábados, das *08:00 às 12:00.*\n\n"
                "Qual equipamento ou serviço de eletrônica você precisa?"
            )
        else:
            resposta_ia(number, msg_text, urgente=fora_expediente)
    elif estado == "logistica":
        if texto == "1":
            estado_cliente[number] = {"estado": "shopee", "time": time.time()}
            send_message(number,
                "Você escolheu *Shopee*. 🛍️\n\n"
                "📦 *Para Devolução:*\n"
                "O pacote deve estar bem fechado (caixa original ou outra de no mínimo 10x15 cm).\n\n"
                "Você deve apresentar o *código de barras* junto com o pacote. "
                "Se não puder vir pessoalmente, pode enviar o pacote com outra pessoa — "
                "basta ela ter o código de barras (pode ser um print do app).\n\n"
                "⚠️ *Atenção aos nossos horários:*\n"
                "Segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n"
                "Sábado: das 8:00 as 12:00."
            )
        elif texto == "2":
            estado_cliente[number] = {"estado": "jt", "time": time.time()}
            send_message(number,
                "Você escolheu *J&T Express e TikTok*. 🚚\n\n"
                "📱 *Para TikTok Shop:*\n"
                "Recebemos encomendas de vendedores.\n"
                "⚠️ *Horário de corte:* até às 16:00.\n\n"
                "🔄 *Para Devoluções:*\n"
                "Em breve! Estamos preparando o sistema para receber devoluções.\n\n"
                "⚠️ *Atenção aos nossos horários:*\n"
                "Segunda a sexta, das 08:00 às 12:00 e das 13:30 às 18:00.\n"
                "Sábado: das 8:00 as 12:00."
            )
        else:
            resposta_ia(number, msg_text, urgente=fora_expediente)
    elif estado == "outros":
        if texto == "1":
            estado_cliente[number] = {"estado": "outros_gerencia", "time": time.time()}
            transferir_para_equipe(number, msg_text, "GERÊNCIA")
        elif texto == "2":
            estado_cliente[number] = {"estado": "outros_tecnico", "time": time.time()}
            transferir_para_equipe(number, msg_text, "TÉCNICO")
        else:
            resposta_ia(number, msg_text, urgente=fora_expediente)
    else:
        if texto in ["1", "2", "3", "4"]:
            menu_principal(number)
        else:
            resposta_ia(number, msg_text, urgente=fora_expediente)

def buscar_novas_mensagens():
    global mensagens_processadas
    url = f"{EVOLUTION_API_URL}/chat/findMessages/{INSTANCE}"
    headers = {"apikey": API_KEY, "Content-Type": "application/json"}
    data = {"where": {}, "limit": 20}
    try:
        response = requests.post(url, json=data, headers=headers, timeout=10)
        resultado = response.json() or {}
        mensagens = (resultado.get("messages") or {}).get("records", [])
        agora = time.time()
        numero_loja = "555195188818"

        for msg in mensagens:
            msg_id = (msg.get("key") or {}).get("id") or msg.get("id")
            key = msg.get("key") or {}
            from_me = key.get("fromMe", False)
            msg_type = msg.get("messageType", "")
            message = msg.get("message") or {}
            remote_jid = key.get("remoteJidAlt", "") or key.get("remoteJid", "")
            number = remote_jid.split("@")[0] if remote_jid else ""
            ts = msg.get("messageTimestamp", 0)

            if msg_id in ids_enviados:
                continue

            conversation = extrair_texto(msg_type, message, msg_id)

            if not number:
                continue
            if number == numero_loja:
                continue

            if from_me and msg_type in ["conversation", "extendedTextMessage", "audioMessage", "pttMessage"] and (agora - ts) < 120:
                pausado_ate[number] = agora + 900
                print(f"[MODO HUMANO] Sil digitou. Bot pausado para {number} por 15 min.")
                continue
            if number in pausado_ate and agora < pausado_ate[number]:
                continue

            if (not from_me) and conversation:
                if (agora - ts) < 900 and msg_id not in mensagens_processadas:
                    mensagens_processadas.add(msg_id)
                    print(f"[NOVA MSG] De {number} ({msg_type}): {conversation}")

                    if conversation.startswith("[AUDIO:"):
                        estado_atual = estado_cliente.get(number, {}).get("estado", "inicio")

                        if estado_atual == "outros_tecnico":
                            send_message(number,
                                "Áudio recebido! 🎙️ Nossa equipe *técnica* vai ouvir e te responder em breve. "
                                "Obrigado! 🙂\n\nPara voltar ao menu, digite *0*."
                            )
                            send_message(NUMERO_TECNICO,
                                f"🎙️ *ÁUDIO RECEBIDO* do cliente {number}\n\n"
                                f"O cliente enviou um áudio solicitando suporte técnico. "
                                f"Por favor, ouça e responda no chat."
                            )
                        elif estado_atual == "outros_gerencia":
                            send_message(number,
                                "Áudio recebido! 🎙️ A *gerência* vai ouvir e te responder em breve. "
                                "Obrigado! 🙂\n\nPara voltar ao menu, digite *0*."
                            )
                            send_message(NUMERO_GERENCIA,
                                f"🎙️ *ÁUDIO RECEBIDO* do cliente {number}\n\n"
                                f"O cliente enviou um áudio solicitando falar com a gerência. "
                                f"Por favor, ouça e responda no chat."
                            )
                        else:
                            send_message(number,
                                "Olá! Desculpas, mas no momento eu ainda não consigo ouvir áudios. 🎙️\n\n"
                                "💡 *Dica:* Se preferir, escolha a opção *4 - Falar com atendente* "
                                "e lá você pode enviar áudios que nossa equipe vai ouvir!\n\n"
                                "Ou, se preferir digitar, escolha uma opção abaixo:\n\n"
                                "*1* - Assistência Técnica\n"
                                "*2* - Logística\n"
                                "*3* - Garantia estendida\n"
                                "*4* - Falar com atendente\n\n"
                                "👉 *Responda com o número da opção desejada.*"
                            )
                    else:
                        if "técnico" in conversation.lower() or "tecnico" in conversation.lower():
                            if esta_aberto():
                                send_message(number,
                                    "Beleza! Vou te passar pro técnico agora. 😊\n\n"
                                    "Aguarde, ele vai te responder em breve."
                                )
                            else:
                                send_message(number,
                                    "Beleza! Vou te passar pro técnico. 😊\n\n"
                                    "🌙 No momento estamos fora do horário. Pode deixar o recado, que o técnico te chama assim que possível, ok?"
                                )
                            send_message(NUMERO_TECNICO,
                                f"🔧 *CLIENTE SOLICITOU TÉCNICO DIRETO*\n\n"
                                f"Cliente: {number}\n"
                                f"Mensagem: {conversation}\n\n"
                                f"Por favor, responda no chat."
                            )
                            print(f"[ATALHO TÉCNICO] {number} transferido direto")
                            mensagens_processadas.add(msg_id)
                            continue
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
    return "Bot Sil Informática - Online (Menus + Modo Humano + IA Gemini + Feriados 2027 + FAQ)"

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
