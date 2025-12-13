from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional, Dict, List
from collections import defaultdict
import threading
import time
import sys
import uvicorn
import requests # Necessário instalar: pip install requests

app = FastAPI()

# ------------------------------------------------------------
# Estado global
# ------------------------------------------------------------
myProcessId = 0          
timestamp = 0            
posts: Dict[str, 'Event'] = {} # Alterado para Dict para acesso direto por ID
replies = defaultdict(list)    # Mantém lista de replies agrupados por parentEvtId

processes = [
    "localhost:8080",
    "localhost:8081",
    "localhost:8082",
]

# ------------------------------------------------------------
# Modelo de evento
# ------------------------------------------------------------
class Event(BaseModel):
    processId: int
    evtId: str
    parentEvtId: Optional[str] = None
    author: str
    text: str
    timestamp: Optional[int] = None

# ------------------------------------------------------------
# Endpoints HTTP
# ------------------------------------------------------------

@app.post("/post")
def post(msg: Event):
    global timestamp
    
    # 1. Lógica de Relógio Lógico (Se sou o autor)
    if msg.processId == myProcessId:
        timestamp += 1
        msg.timestamp = timestamp
    
    # 2. Processar localmente
    processMsg(msg)
    
    # 3. Reencaminhar (Broadcast) para os vizinhos
    # Envia para todos, exceto eu mesmo
    for idx, host in enumerate(processes):
        if idx != myProcessId:
            # Simula um delay maior para a réplica 0 para forçar a orfandade em testes
            # se quisermos testar envio desordenado propositalmente.
            url = f"http://{host}/share"
            async_send(url, msg.dict())
            
    return {"status": "posted", "local_timestamp": timestamp}


@app.post("/share")
def share(msg: Event):
    global timestamp
    
    # Na consistência eventual simples, ao receber, atualizamos nosso relógio
    # para ficar sincronizado com o maior valor visto (algoritmo de Lamport padrão),
    # mas NÃO alteramos o timestamp da mensagem original.
    if msg.timestamp and msg.timestamp > timestamp:
        timestamp = msg.timestamp
    
    # Processa a mensagem recebida
    processMsg(msg)
    
    return {"status": "received"}


# ------------------------------------------------------------
# Funções auxiliares
# ------------------------------------------------------------

def _send_worker(url: str, payload: dict):
    try:
        # Pequeno delay aleatório ou fixo para debug pode ser inserido aqui
        # time.sleep(1) 
        requests.post(url, json=payload, timeout=2)
    except Exception as e:
        print(f"[Erro Rede] Falha ao enviar para {url}: {e}")

def async_send(url: str, payload: dict):
    # Cria uma thread para não bloquear a resposta do endpoint atual
    t = threading.Thread(target=_send_worker, args=(url, payload))
    t.start()


def processMsg(msg: Event):
    print(f"--- Recebido evento {msg.evtId} vindo de P{msg.processId} ---")
    
    # Armazenamento
    if msg.parentEvtId is None:
        # É um post raiz
        if msg.evtId not in posts:
            posts[msg.evtId] = msg
    else:
        # É uma resposta (reply)
        # Verifica duplicidade simples (opcional)
        already_exists = any(r.evtId == msg.evtId for r in replies[msg.parentEvtId])
        if not already_exists:
            replies[msg.parentEvtId].append(msg)
            # Ordena replies por timestamp (opcional, apenas para visualização)
            replies[msg.parentEvtId].sort(key=lambda x: x.timestamp or 0)

    showFeed()


# ------------------------------------------------------------
# Apresentação / debug
# ------------------------------------------------------------

def showFeed():
    print("\n" + "="*40)
    print(f" FEED DA RÉPLICA {myProcessId} (Relógio: {timestamp})")
    print("="*40)
    
    # 1. Exibir Posts conhecidos e seus replies
    # Ordenamos os posts pelo timestamp para exibição
    sorted_posts = sorted(posts.values(), key=lambda x: x.timestamp or 0)
    
    for p in sorted_posts:
        print(f"POST [{p.evtId}] @{p.timestamp} {p.author}: {p.text}")
        
        # Verifica se há replies para este post
        if p.evtId in replies:
            for r in replies[p.evtId]:
                print(f"   └── REPLY [{r.evtId}] @{r.timestamp} {r.author}: {r.text}")
    
    # 2. Exibir Replies Órfãos (Consistência Eventual permite isso!)
    # São replies cujo parentEvtId não está na lista de posts
    print("-" * 40)
    print(" ITENS ÓRFÃOS / FORA DE ORDEM:")
    orphans_found = False
    
    for parent_id, reply_list in replies.items():
        if parent_id not in posts:
            orphans_found = True
            print(f" > Post Pai '{parent_id}' DESCONHECIDO. Replies pendentes:")
            for r in reply_list:
                print(f"   ??? REPLY [{r.evtId}] @{r.timestamp} {r.author}: {r.text}")

    if not orphans_found:
        print(" (Nenhum órfão no momento)")
    print("="*40 + "\n")


# ------------------------------------------------------------
# Inicialização
# ------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python script.py <processId [0, 1, 2]>")
        sys.exit(1)
        
    myProcessId = int(sys.argv[1])
    
    if myProcessId < 0 or myProcessId >= len(processes):
        print("ID inválido.")
        sys.exit(1)

    host_port = processes[myProcessId]
    host, port = host_port.split(":")
    
    print(f"Iniciando Processo {myProcessId} em {host}:{port}...")
    
    # Rodar servidor
    uvicorn.run(app, host=host, port=int(port))