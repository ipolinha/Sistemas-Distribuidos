# Sistemas-Distribuidos
## Algoritmos de Sistemas Distribuídos em Kubernetes
### Este projeto implementa uma demonstração prática de três algoritmos clássicos de sistemas distribuídos, executados em um ambiente Kubernetes (Minikube). A aplicação simula um cluster de 3 processos que se comunicam via API REST para coordenar ações.

🚀 Funcionalidades
 - O sistema instancia 3 nós (dist-node-0, dist-node-1, dist-node-2) que implementam os seguintes protocolos:
 - Multicast com Ordenação Total (Lamport):
    - Garante que todas as mensagens enviadas sejam entregues na mesma ordem em todos os processos.
    - Usa Relógios Lógicos de Lamport e filas de prioridade.
    - Inclui simulação de atraso de mensagens para provar a consistência.

- Exclusão Mútua Distribuída (Ricart-Agrawala):
   - Algoritmo baseado em permissões para acesso a uma Seção Crítica (SC).
   - Garante que apenas um processo acesse o recurso compartilhado por vez.
- Eleição de Líder (Algoritmo do Valentão/Bully):
   - Elege o processo com o maior ID como coordenador do sistema.
   - Resiliente a falhas de processos.

🛠️ Tecnologias Utilizadas
 - Linguagem: Python 3.9
 - Framework Web: Flask (API REST)
 - Orquestração: Kubernetes (StatefulSet & Headless Service)
 - Comunicação: HTTP/JSON
 - Ambiente de Teste: Minikube
📋 Pré-requisitos
 - Minikube instalado e rodando.
 - Kubectl configurado.
 - Docker instalado.

⚙️ Instalação e Execução
 - Siga os passos abaixo para subir o ambiente:

  1. Preparar o Ambiente Docker
   Aponte o daemon do Docker para o Minikube para que ele enxergue as imagens locais:
    Bash :  eval $(minikube docker-env)
  2. Construir a Imagem
  Na raiz do projeto (onde está o Dockerfile e app.py):
  Bash: docker build -t dist-algo:v1 .
  3. Deploy no Kubernetes
  Aplique os manifestos (Service e StatefulSet):
  Bash: kubectl apply -f k8s-distribuidos.yaml
  Verifique se os 3 pods estão rodando:
  Bash kubectl get pods -w
  
  # Aguarde até que dist-node-0, 1 e 2 estejam "Running"
  🧪 Como Testar (Demonstração)
  - Você pode interagir com os nós usando kubectl exec e curl.
  - Cenário 1: Multicast Totalmente Ordenado
  - Envio normal:
  - Bash:
     # Envia mensagem a partir do Nó 2
      kubectl exec dist-node-2 -- curl -X POST -H "Content-Type: application/json" -d '{"msg": "Olá Mundo"}' http://localhost:5000/multicast/send
     Simular Atraso (Prova de conceito): Isso fará com que o Nó 1 demore a responder o ACK, travando o processamento nos outros nós até que a ordem seja garantida.
  - Bash:
    # Ativa atraso no Nó 1
    kubectl exec dist-node-1 -- curl -X POST http://localhost:5000/config/delay
  
  # Envie outra mensagem e verifique os logs para ver a espera
   - kubectl exec dist-node-2 -- curl -X POST -H "Content-Type: application/json" -d '{"msg": "Mensagem com Delay"}' http://localhost:5000/multicast/send
 
  Cenário 2: Exclusão Mútua (Mutex)
  - Solicite acesso à seção crítica. O processo ficará ocupado por 3 segundos.
  Bash:   
  # Nó 0 pede acesso
  kubectl exec dist-node-0 -- curl -X POST http://localhost:5000/mutex/request
  Se você tentar requisitar com outro nó imediatamente, ele aguardará a liberação:
  Bash:   # Tente isso logo após o comando anterior
  kubectl exec dist-node-1 -- curl -X POST http://localhost:5000/mutex/request
  
  Cenário 3: Eleição de Líder
  Force o início de uma eleição a partir de um nó com ID baixo:
  Bash
  
  kubectl exec dist-node-0 -- curl -X POST http://localhost:5000/election/start
  Resultado esperado: O nó dist-node-2 (maior ID ativo) se proclamará líder.
  
  📂 Estrutura de Arquivos
  app.py: Código fonte da aplicação Python contendo a lógica dos 3 algoritmos.
  
  Dockerfile: Instruções para empacotar a aplicação.
  
  k8s-distribuidos.yaml: Definição do Service (Headless) e StatefulSet do Kubernetes.
  
  📝 Detalhes de Implementação
  IDs dos Processos: Definidos automaticamente pelo hostname do StatefulSet (dist-node-{id}).
  
  Relógio: Utiliza LOGICAL_CLOCK (Lamport) incrementado a cada evento.
  
  Concorrência: Uso de threading.Lock para segurança do relógio e heapq para filas de prioridade de mensagens.
