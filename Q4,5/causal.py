from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional, List, Dict
from collections import defaultdict
import threading
import sys
import uvicorn
import requests
import time

app = FastAPI()

# ------------------------------------------------------------
# Configurações
# ------------------------------------------------------------
processes = [
    "localhost:8080",
    "localhost:8081",
    "localhost:8082",
]
NUM_PROCESSES = len(processes)

# ------------------------------------------------------------
# Estado global (Causal)
# ------------------------------------------------------------
myProcessId = 0

# Relógio Vetorial: [0, 0, 0]
myClock = [0] * NUM_PROCESSES 

# Buffer de Entrega: Guarda mensagens que chegaram fora de ordem
deliveryBuffer: List['Event'] = []

posts: Dict[str, 'Event'] = {}
replies = defaultdict(list)

# ------------------------------------------------------------
# Modelo de evento (Com Timestamp Vetorial)
# ------------------------------------------------------------
class Event(BaseModel):
    processId: int
    evtId: str
    parentEvtId: Optional[str] = None
    author: str
    text: str
    # O timestamp agora é uma lista de inteiros (Vetor)
    timestamp: Optional[List[int]] = None

# ------------------------------------------------------------
# Lógica Causal (O Coração do Algoritmo)
# ------------------------------------------------------------

def can_deliver(msg: Event) -> bool:
    """
    Verifica se a mensagem pode ser entregue segundo a Consistência Causal.
    Regras:
    1. É a próxima mensagem esperada desse remetente? (V_msg[j] == V_local[j] + 1)
    2. Eu já vi tudo o que esse remetente viu? (V_msg[k] <= V_local[k] para k != j)
    """
    sender = msg.processId
    msg_clock = msg.timestamp
    
    # Regra 1: Sequência do remetente
    if msg_clock[sender] != myClock[sender] + 1:
        return False
    
    # Regra 2: Histórico causal (check nos outros vizinhos)
    for k in range(NUM_PROCESSES):
        if k != sender:
            if msg_clock[k] > myClock[k]:
                return False
                
    return True

def try_deliver_buffer():
    """
    Tenta entregar mensagens que estão paradas no buffer.
    Sempre que o relógio muda, chamamos isso, pois pode desbloquear mensagens antigas.
    """
    changed = True
    while changed:
        changed = False
        # Itera sobre uma cópia para poder remover itens da lista original
        for msg in list(deliveryBuffer):
            if can_deliver(msg):
                # Remove do buffer
                deliveryBuffer.remove(msg)
                
                # Atualiza relógio local
                # Na causal, atualizamos apenas o índice do remetente para igualar o dele
                myClock[msg.processId] += 1
                
                # Aplica na aplicação
                apply_to_feed(msg)
                
                print(f" >>> Mensagem {msg.evtId} SAIU do buffer e foi entregue.")
                changed = True # Se entregamos uma, devemos re-checar o buffer todo

# ------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------

@app.post("/post")
def post(msg: Event):
    # 1. Incrementa meu próprio relógio antes de criar o evento
    myClock[myProcessId] += 1
    
    # 2. Carimba a mensagem com uma CÓPIA do relógio atual
    msg.timestamp = list(myClock)
    msg.processId = myProcessId # Garante que o ID está correto
    
    # 3. Aplica localmente (eventos locais são sempre causais imediatamente)
    apply_to_feed(msg)
    
    # 4. Broadcast para os outros
    for idx, host in enumerate(processes):
        if idx != myProcessId:
            url = f"http://{host}/share"
            async_send(url, msg.dict())
            
    return {"status": "posted", "vector_clock": myClock}


@app.post("/share")
def share(msg: Event):
    """
    Recebe mensagem de fora. NÃO aplica imediatamente.
    Coloca no buffer e tenta entregar.
    """
    print(f"--- Recebido evento {msg.evtId} (Clock: {msg.timestamp}) ---")
    
    # Adiciona ao buffer
    deliveryBuffer.append(msg)
    
    # Tenta entregar (se respeitar a ordem causal)
    try_deliver_buffer()
    
    # Mostra estado atual (incluindo o que está preso no buffer)
    showFeed()
    
    return {"status": "queued_or_delivered"}

# ------------------------------------------------------------
# Funções de Aplicação e Rede
# ------------------------------------------------------------

def apply_to_feed(msg: Event):
    """Efetivamente coloca o dado nas estruturas de visualização (posts/replies)"""
    if msg.parentEvtId is None:
        if msg.evtId not in posts:
            posts[msg.evtId] = msg
    else:
        # Só adiciona se não for duplicado
        already_exists = any(r.evtId == msg.evtId for r in replies[msg.parentEvtId])
        if not already_exists:
            replies[msg.parentEvtId].append(msg)
            # Ordena visualmente (opcional)
            replies[msg.parentEvtId].sort(key=lambda x: str(x.timestamp))
    showFeed()

def _send_worker(url: str, payload: dict):
    try:
        # Pequeno delay para dar tempo de ver as coisas acontecendo
        # time.sleep(0.5) 
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"[Erro Rede] Falha ao enviar para {url}: {e}")

def async_send(url: str, payload: dict):
    t = threading.Thread(target=_send_worker, args=(url, payload))
    t.start()

def showFeed():
    print("\n" + "="*50)
    print(f" FEED DA RÉPLICA {myProcessId} | Clock Local: {myClock}")
    print("="*50)
    
    # 1. Feed Entregue
    sorted_posts = sorted(posts.values(), key=lambda x: str(x.timestamp))
    for p in sorted_posts:
        print(f"POST [{p.evtId}] {p.timestamp} {p.author}: {p.text}")
        if p.evtId in replies:
            for r in replies[p.evtId]:
                print(f"   └── REPLY [{r.evtId}] {r.timestamp} {r.author}: {r.text}")

    # 2. Buffer (A grande diferença!)
    print("-" * 50)
    print(f" BUFFER DE ESPERA (Causalidade não satisfeita): {len(deliveryBuffer)} itens")
    for b in deliveryBuffer:
        print(f" [Bloqueado] Origem: P{b.processId} | Clock Msg: {b.timestamp} | Esperando meu clock avançar...")
    print("="*50 + "\n")

# ------------------------------------------------------------
# Main
# ------------------------------------------------------------
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Uso: python causal.py <processId [0..{NUM_PROCESSES-1}]>")
        sys.exit(1)
        
    myProcessId = int(sys.argv[1])
    host, port = processes[myProcessId].split(":")
    print(f"Iniciando CAUSAL Node {myProcessId} em {host}:{port}...")
    uvicorn.run(app, host=host, port=int(port))