from flask import Flask, jsonify, request
import requests

app = Flask(__name__)

API_URL = "https://pool-evolution-api-001.cloud.pageup.dev.br"
API_KEY = "c31cdb2d4e5ab4751342ca31e7debeb2"
INSTANCE = "WhatsSilInfo"
HEADERS = {"Content-Type": "application/json", "apikey": API_KEY}

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.json
    if data.get('event') == 'messages.upsert':
        msg = data.get('data')
        if msg and not msg.get('key', {}).get('fromMe'):
            sender = msg['key']['remoteJid']
            text = ""
            if 'conversation' in msg.get('message', {}):
                text = msg['message']['conversation']
            elif 'extendedTextMessage' in msg.get('message', {}):
                text = msg['message']['extendedTextMessage']['text']
            
            text = text.lower().strip()
            
            if text in ['oi', 'olá', 'ola', 'bom dia', 'boa tarde', 'boa noite', 'menu', 'inicio', 'início']:
                send_text(sender, "Olá! Seja bem-vindo à Sil Informática & Eletrônicos.\nComo posso te ajudar hoje?\n\n1 - Assistência Técnica\n2 - Logística\n3 - Garantia estendida\n4 - Outros assuntos\n\nDigite o número da opção desejada.")
            elif text == '1':
                send_text(sender, "Você escolheu *Assistência Técnica*. Nosso horário é seg-sex 08-12 e 13:30-18. Sábados com agendamento. Qual equipamento precisa de reparo?")
            elif text == '2':
                send_text(sender, "Você escolheu *Logística*. Atendemos coleta e despacho (Shopee e J&T) seg-sex 08-12 e 13:30-18. Como posso ajudar com sua encomenda?")
            elif text == '3':
                send_text(sender, "Você escolheu *Garantia Estendida*. Por favor, informe o número da OS ou do equipamento.")
            elif text == '4':
                send_text(sender, "Você escolheu *Outros assuntos*. Um atendente humano logo falará com você. Aguarde um momento.")
            else:
                send_text(sender, "Não entendi. Digite *menu* para ver as opções novamente.")
    return jsonify({"status": "ok"}), 200

def send_text(phone, text):
    url = f"{API_URL}/message/sendText/{INSTANCE}"
    payload = {"number": phone, "text": text}
    requests.post(url, json=payload, headers=HEADERS)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
