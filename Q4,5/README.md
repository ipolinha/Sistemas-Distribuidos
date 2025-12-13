# Simulação de Consistência em Sistemas Distribuídos

Este repositório contém uma implementação prática de conceitos fundamentais de Sistemas Distribuídos, simulando uma rede social descentralizada (como um feed de posts e respostas) utilizando **Python** e **FastAPI**.

O objetivo é demonstrar a diferença prática entre **Consistência Eventual** e **Consistência Causal** em um ambiente com múltiplas réplicas.

## 📋 Sobre o Projeto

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

## 🛠️ Tecnologias Utilizadas

* **Linguagem:** Python 3.x
* **Framework Web:** FastAPI
* **Servidor:** Uvicorn
* **Comunicação:** Requests (HTTP REST)

## 🚀 Instalação e Execução

### 1. Pré-requisitos

Certifique-se de ter o Python instalado. Instale as dependências necessárias:

```bash
pip install fastapi uvicorn requests
