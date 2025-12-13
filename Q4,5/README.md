# Simulação de Consistência em Sistemas Distribuídos

Este repositório contém uma implementação prática de conceitos fundamentais de Sistemas Distribuídos, simulando uma rede social descentralizada (como um feed de posts e respostas) utilizando **Python** e **FastAPI**.

O objetivo é demonstrar a diferença prática entre **Consistência Eventual** e **Consistência Causal** em um ambiente com múltiplas réplicas.

##  Sobre o Projeto

O projeto simula um cluster de 3 processos (nós/réplicas) que se comunicam via HTTP. Cada processo mantém seu próprio estado local (feed de notícias).

Foram implementados dois modelos de consistência:

1.  **Consistência Eventual (`script.py`)**:
    * Usa **Relógios Lógicos de Lamport** (inteiros).
    * Aceita mensagens fora de ordem.
    * Permite que uma "Resposta" (Reply) apareça antes do "Post Original" (Parent) caso haja atraso na rede (fenômeno de orfandade), corrigindo-se apenas quando o pai chega.

2.  **Consistência Causal (`causal.py`)**:
    * Usa **Relógios Vetoriais** (Vector Clocks).
    * Implementa um **Buffer de Entrega**.
    * Garante que se o evento A causou o evento B, nenhuma réplica verá B antes de A. Mensagens que chegam "antes da hora" ficam retidas no buffer até que suas dependências causais sejam satisfeitas.

##  Tecnologias Utilizadas

* **Linguagem:** Python 3.x
* **Framework Web:** FastAPI
* **Servidor:** Uvicorn
* **Comunicação:** Requests (HTTP REST)

##  Instalação e Execução

### 1. Pré-requisitos

Certifique-se de ter o Python instalado. Instale as dependências necessárias:

```bash
pip install fastapi uvicorn requests
```

2. Rodando o Cluster
Para simular o sistema distribuído, você precisa abrir 3 terminais diferentes, um para cada réplica.

Terminal 1 (Réplica 0 - Porta 8080):

```Bash

# Para Consistência Eventual
python script.py 0 
# OU para Consistência Causal
python causal.py 0
Terminal 2 (Réplica 1 - Porta 8081):
```
```Bash

python script.py 1  # ou causal.py 1
Terminal 3 (Réplica 2 - Porta 8082):
```
```Bash

python script.py 2  # ou causal.py 2
```
# Cenários de Teste
Para validar os conceitos, recomenda-se usar o PowerShell ou Curl para injetar mensagens e simular atrasos de rede.

## Cenário A: Testando a Consistência Eventual (script.py)
Neste teste, simulamos que uma Resposta chega na Réplica 0 antes do Post Original.

Envie a Resposta (Reply) Órfã primeiro:

```PowerShell

Invoke-RestMethod -Uri "http://localhost:8080/share" -Method Post -ContentType "application/json" -Body '{
    "processId": 2, "evtId": "reply_orphan", "parentEvtId": "post_atrasado", "author": "Alice", "text": "Vi isso antes do pai!", "timestamp": 15
}'
```
Resultado: A Réplica 0 mostrará o Reply como "ITEM ÓRFÃO" imediatamente.

Envie o Post Original depois:

```PowerShell

Invoke-RestMethod -Uri "http://localhost:8080/share" -Method Post -ContentType "application/json" -Body '{
    "processId": 1, "evtId": "post_atrasado", "parentEvtId": null, "author": "Bob", "text": "Post original", "timestamp": 10
}'
```
Resultado: O sistema converge e organiza o feed corretamente.

## Cenário B: Testando a Consistência Causal (causal.py)
Neste teste, o sistema deve impedir que a resposta seja visualizada antes do post original.

Envie a Resposta Causal primeiro: Note o timestamp vetorial [0, 1, 1], indicando que o autor já viu uma mensagem do Processo 1.

```PowerShell

Invoke-RestMethod -Uri "http://localhost:8080/share" -Method Post -ContentType "application/json" -Body '{
    "processId": 2, "evtId": "reply_causal", "parentEvtId": "post_causal", "author": "Alice", "text": "Isso vai pro buffer", "timestamp": [0, 1, 1]
}'
```
Resultado: A mensagem NÃO aparece no feed. O terminal mostra: BUFFER DE ESPERA ... [Bloqueado].

Envie o Post Original: Timestamp [0, 1, 0] satisfaz a dependência que faltava.

```PowerShell

Invoke-RestMethod -Uri "http://localhost:8080/share" -Method Post -ContentType "application/json" -Body '{
    "processId": 1, "evtId": "post_causal", "parentEvtId": null, "author": "Bob", "text": "Post Pai", "timestamp": [0, 1, 0]
}'
```
Resultado: O Post aparece e, imediatamente depois, o Reply é liberado do buffer e exibido.
