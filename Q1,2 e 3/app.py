import os
import time
import socket
import threading
import requests
import heapq
import random
from flask import Flask, request, jsonify

app = Flask(__name__)

# --- CONFIGURAÇÃO E ESTADO ---

# Nome do Pod no StatefulSet será algo como 'dist-node-0'
HOSTNAME = socket.gethostname()
try:
    MY_ID = int(HOSTNAME.split('-')[-1])
except:
    MY_ID = 0  # Fallback para testes locais

# Total de processos
N_PEERS = 3
PEERS = [f"dist-node-{i}.dist-service" for i in range(N_PEERS)]

# Relógio Lógico (Dica: sorteio inicial)
LOGICAL_CLOCK = random.randint(0, 10)
CLOCK_LOCK = threading.Lock()

# Estruturas para Multicast Totalmente Ordenado
# Heap (Fila de Prioridade): armazena tuplas (timestamp, pid, msg_content, msg_id, type)
MSG_QUEUE = [] 
ACK_COUNTS = {} # Mapa: msg_id -> conjunto de pids que deram ack
DELIVERED_MSGS = set()

# Controle de Atraso (Para teste Q1)
DELAY_ACKS = False

# Estado para Eleição (Bully)
COORDINATOR_ID = -1

# --- FUNÇÕES AUXILIARES ---

def get_clock():
    with CLOCK_LOCK:
        return LOGICAL_CLOCK

def tick_clock(received_time=None):
    global LOGICAL_CLOCK
    with CLOCK_LOCK:
        if received_time:
            LOGICAL_CLOCK = max(LOGICAL_CLOCK, received_time) + 1
        else:
            LOGICAL_CLOCK += 1
        return LOGICAL_CLOCK

def broadcast(endpoint, data):
    """Envia mensagem para TODOS os processos (incluindo a si mesmo se necessário, mas aqui focamos nos outros)"""
    for i, peer in enumerate(PEERS):
        # Em produção, usar threads/async para não bloquear
        try:
            url = f"http://{peer}:5000{endpoint}"
            # Timeout curto para não travar a demo
            threading.Thread(target=requests.post, args=(url,), kwargs={'json': data, 'timeout': 2}).start()
        except Exception as e:
            print(f"Erro ao enviar para {peer}: {e}")

# --- Q1: MULTICAST C/ ORDENAÇÃO TOTAL (LAMPORT) ---

@app.route('/multicast/send', methods=['POST'])
def send_msg():
    """Endpoint para o usuário iniciar uma mensagem"""
    content = request.json.get('msg', 'Ola')
    msg_id = f"{MY_ID}-{time.time()}" # ID único da mensagem
    
    ts = tick_clock()
    
    msg_data = {
        'id': msg_id,
        'sender': MY_ID,
        'ts': ts,
        'content': content,
        'type': 'DATA'
    }
    
    # Broadcast para todos (incluindo a si mesmo logicamente)
    broadcast('/multicast/receive', msg_data)
    return jsonify({"status": "Mensagem enviada", "msg_data": msg_data})

@app.route('/multicast/receive', methods=['POST'])
def receive_msg():
    global MSG_QUEUE
    data = request.json
    
    # Atualiza relógio
    tick_clock(data['ts'])
    
    # Adiciona na fila de prioridade
    # A tupla garante ordem por TS, depois por ID do processo (desempate)
    heapq.heappush(MSG_QUEUE, (data['ts'], data['sender'], data['content'], data['id'], data['type']))
    
    # Simulação de Atraso (Dica da tarefa)
    if DELAY_ACKS and data['sender'] != MY_ID:
        time.sleep(5) 

    # Envia ACK broadcast
    ack_data = {
        'msg_id': data['id'],
        'sender': MY_ID,
        'ts': get_clock(),
        'type': 'ACK'
    }
    broadcast('/multicast/ack', ack_data)
    
    return jsonify({"status": "Recebido"})

@app.route('/multicast/ack', methods=['POST'])
def receive_ack():
    data = request.json
    msg_id = data['msg_id']
    sender = data['sender']
    
    if msg_id not in ACK_COUNTS:
        ACK_COUNTS[msg_id] = set()
    ACK_COUNTS[msg_id].add(sender)
    
    check_delivery()
    return jsonify({"status": "ACK processado"})

def check_delivery():
    """Verifica se a mensagem no topo da fila pode ser processada"""
    global MSG_QUEUE
    
    # Enquanto houver mensagens na fila
    while MSG_QUEUE:
        # Olha a primeira mensagem sem remover (peek)
        top_ts, top_sender, top_content, top_id, m_type = MSG_QUEUE[0]
        
        # Regra de Lamport: 
        # 1. Tenho a mensagem na fila.
        # 2. Recebi ACKs de TODOS os processos para essa mensagem?
        # (Simplificação: Contamos 3 acks, assumindo que todo mundo recebeu)
        
        acks = ACK_COUNTS.get(top_id, set())
        
        if len(acks) == N_PEERS:
            # Remove da fila e processa
            heapq.heappop(MSG_QUEUE)
            if top_id not in DELIVERED_MSGS:
                print(f" [PROCESSADO] Msg: '{top_content}' | Origem: {top_sender} | TS: {top_ts} | Meu Clock: {get_clock()}")
                DELIVERED_MSGS.add(top_id)
        else:
            # Se a primeira não pode ser entregue, ninguém mais pode (ordenação total)
            break

# Endpoint para ativar o modo de atraso (Teste)
@app.route('/config/delay', methods=['POST'])
def set_delay():
    global DELAY_ACKS
    DELAY_ACKS = True
    return jsonify({"status": "Atraso de ACK ativado neste nó"})

# --- Q2: EXCLUSÃO MÚTUA DISTRIBUÍDA (RICART-AGRAWALA) ---
# Usa a mesma lógica de relógios, mas com mensagens de REQUEST e REPLY
# Implementação simplificada para demonstrar o conceito

MUTEX_QUEUE = []
REPLIES_RECEIVED = 0
WANT_CRITICAL_SECTION = False
IN_CRITICAL_SECTION = False

@app.route('/mutex/request', methods=['POST'])
def request_mutex():
    global WANT_CRITICAL_SECTION, REPLIES_RECEIVED
    WANT_CRITICAL_SECTION = True
    REPLIES_RECEIVED = 0
    ts = tick_clock()
    
    req_data = {'sender': MY_ID, 'ts': ts, 'type': 'REQ'}
    
    print(f"[MUTEX] Solicitando acesso. TS: {ts}")
    # Envia para todos OUTROS (N-1)
    for i, peer in enumerate(PEERS):
        if i != MY_ID:
            requests.post(f"http://{peer}:5000/mutex/receive_req", json=req_data)
            
    # Espera ativa simples (em produção usaríamos eventos/condições)
    # Aguarda receber N-1 replies
    while REPLIES_RECEIVED < (N_PEERS - 1):
        time.sleep(0.1)
        
    print("[MUTEX] Entrei na Seção Crítica!")
    time.sleep(3) # Trabalha...
    print("🚪 [MUTEX] Saindo da Seção Crítica.")
    
    WANT_CRITICAL_SECTION = False
    
    # Responde aos pendentes
    while MUTEX_QUEUE:
        req = heapq.heappop(MUTEX_QUEUE)
        send_reply(req[1]) # req[1] é sender_id
        
    return jsonify({"status": "Ciclo Mutex concluído"})

@app.route('/mutex/receive_req', methods=['POST'])
def receive_mutex_req():
    data = request.json
    req_ts = data['ts']
    req_sender = data['sender']
    
    my_ts = get_clock()
    
    # Se não quero a SC, ou se quero mas o outro pediu antes (ts menor):
    # (Desempate pelo ID se TS for igual)
    priority_other = (req_ts < my_ts) or (req_ts == my_ts and req_sender < MY_ID)
    
    if not WANT_CRITICAL_SECTION or priority_other:
        send_reply(req_sender)
    else:
        # Adia a resposta (coloca na fila)
        heapq.heappush(MUTEX_QUEUE, (req_ts, req_sender))
        
    tick_clock(req_ts)
    return jsonify({"status": "Req recebido"})

@app.route('/mutex/reply', methods=['POST'])
def receive_reply():
    global REPLIES_RECEIVED
    REPLIES_RECEIVED += 1
    return jsonify({"status": "Reply recebido"})

def send_reply(target_id):
    target_url = f"http://dist-node-{target_id}.dist-service:5000/mutex/reply"
    try:
        requests.post(target_url, json={'sender': MY_ID})
    except:
        pass

# --- Q3: ELEIÇÃO DE LÍDER (VALENTÃO / BULLY) ---

@app.route('/election/start', methods=['POST'])
def start_election():
    print(" [ELEIÇÃO] Iniciando eleição...")
    higher_nodes = [i for i in range(N_PEERS) if i > MY_ID]
    
    answered = False
    for node_id in higher_nodes:
        try:
            url = f"http://dist-node-{node_id}.dist-service:5000/election/msg"
            resp = requests.post(url, json={'sender': MY_ID, 'type': 'ELECTION'}, timeout=1)
            if resp.status_code == 200:
                answered = True
        except:
            pass # Nó provavelmento morto
            
    if not answered:
        announce_coordinator()
    
    return jsonify({"status": "Eleição iniciada"})

@app.route('/election/msg', methods=['POST'])
def election_msg():
    data = request.json
    if data['type'] == 'ELECTION':
        # Alguém com ID menor me chamou. Eu respondo (OK) e inicio minha própria eleição
        threading.Thread(target=start_election).start()
        return jsonify({"status": "OK"})
    
    elif data['type'] == 'COORDINATOR':
        global COORDINATOR_ID
        COORDINATOR_ID = data['sender']
        print(f"[COORDENADOR] Novo linder é {COORDINATOR_ID}")
        return jsonify({"status": "Aceito"})

def announce_coordinator():
    global COORDINATOR_ID
    COORDINATOR_ID = MY_ID
    print(f"[VITORIA] Eu ({MY_ID}) sou o novo Coordenador")
    broadcast('/election/msg', {'sender': MY_ID, 'type': 'COORDINATOR'})

# --- MAIN ---

@app.route('/')
def home():
    return jsonify({
        "id": MY_ID, 
        "clock": get_clock(), 
        "queue_len": len(MSG_QUEUE),
        "coordinator": COORDINATOR_ID
    })

if __name__ == '__main__':
    # Flask em modo debug e threaded
    app.run(host='0.0.0.0', port=5000, threaded=True)
