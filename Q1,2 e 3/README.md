# Sistemas Distribuídos: Algoritmos em Kubernetes 

## Autor: Francisca Paula de Souza Braz

## Link Do video de Demostação: https://drive.google.com/file/d/1hpTdA0ReZyaa04JVCIyEpicgBnasnHrb/view


Este repositório contém a implementação prática de algoritmos fundamentais de Sistemas Distribuídos, desenvolvidos em **Python (Flask)** e orquestrados em um cluster **Kubernetes** (utilizando Minikube).

O objetivo é demonstrar a coordenação entre processos concorrentes em um ambiente distribuído.

## Algoritmos Implementados

O sistema instancia 3 nós (`dist-node-0`, `dist-node-1`, `dist-node-2`) que implementam os seguintes protocolos:

### 1. Multicast com Ordenação Total
* **Algoritmo:** Baseado em Relógios Lógicos de Lamport.
* **Funcionamento:** Garante que todas as mensagens enviadas para o grupo sejam entregues na mesma ordem em todos os processos, independentemente de atrasos na rede. Utiliza fila de prioridade e confirmações (ACKs).

### 2. Exclusão Mútua Distribuída
* **Algoritmo:** Ricart-Agrawala.
* **Funcionamento:** Coordena o acesso a um recurso compartilhado (Seção Crítica). Um processo solicita acesso e só entra quando recebe permissão de todos os outros, evitando conflitos (race conditions).

### 3. Eleição de Líder
* **Algoritmo:** Valentão (Bully Algorithm).
* **Funcionamento:** Permite que o sistema eleja automaticamente um coordenador quando necessário. O processo com o maior ID ativo assume a liderança.



## Tecnologias Utilizadas

* **Linguagem:** Python 3.9
* **API:** Flask
* **Orquestração:** Kubernetes (StatefulSet)
* **Ambiente de Desenvolvimento:** Minikube / Docker

## Pré-requisitos

Para executar este projeto, você precisará de:
* [Docker](https://www.docker.com/)
* [Minikube](https://minikube.sigs.k8s.io/)
* [Kubectl](https://kubernetes.io/docs/tasks/tools/)



## Como Executar

Siga os passos abaixo para subir o cluster localmente.

### 1. Configurar o Docker do Minikube
É necessário apontar o daemon do Docker para o Minikube para usar a imagem local.

No **Windows (PowerShell)**:
```powershell
minikube docker-env | Invoke-Expression
```
2. Construir a Imagem
Na raiz do projeto, execute:

```powershell

docker build -t dist-algo:v1 .
```
3. Iniciar o Cluster
Aplique as configurações do Kubernetes:

```powershell

kubectl apply -f k8s-distribuidos.yaml
```
Aguarde até que todos os pods estejam com status Running:

```powershell

kubectl get pods -w
```
Como Testar
Abra dois terminais. No Terminal 1, monitore os logs para ver os algoritmos funcionando:
```powershell
kubectl logs -f dist-node-0
```
No Terminal 2, envie as requisições para testar:
Teste 1: Multicast (Ordenação Total)
Envia uma mensagem do Nó 2. O Nó 0 só processará após receber confirmação de todos.
```powershell
kubectl exec -it dist-node-2 -- curl -X POST -H "Content-Type: application/json" -d '{"msg": "Ola Mundo"}' http://localhost:5000/multicast/send
```
Teste 2: Exclusão Mútua (Mutex)
Solicita acesso à seção crítica. O processo trava o recurso por 3 segundos.
```powershell
kubectl exec dist-node-0 -- curl -X POST http://localhost:5000/mutex/request
```
Teste 3: Eleição de Líder
Força o início de uma eleição pelo nó de menor ID. O nó de maior ID deve vencer.

Bash
```powershell
kubectl exec dist-node-0 -- curl -X POST http://localhost:5000/election/start
```

Estrutura de Arquivos
- app.py: Código fonte da aplicação (Lógica dos algoritmos e API REST).
- Dockerfile: Arquivo de imagem com Python, Flask e configurações de ambiente (PYTHONUNBUFFERED).
- k8s-distribuidos.yaml: Manifestos do Kubernetes (Service Headless e StatefulSet).


