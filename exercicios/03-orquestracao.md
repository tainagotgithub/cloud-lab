# Fase 3 — Orquestração

**Objetivo:** sair de "eu subo os containers na mão" para "eu descrevo o estado que quero e o orquestrador garante".

**Docs desta fase:** [Docker Swarm](https://docs.docker.com/engine/swarm/) · [stack deploy](https://docs.docker.com/reference/cli/docker/stack/deploy/) · [kind](https://kind.sigs.k8s.io/) · [kubectl](https://kubernetes.io/docs/reference/kubectl/) · [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) · [probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)

## O que é um orquestrador?

Até agora, você gerenciava cada container um por um. Um **orquestrador** inverte isso: você declara o estado desejado ("quero 3 réplicas da app, sempre saudáveis") e ele trabalha 24h para manter a realidade igual à declaração:

- Um container cai? Ele sobe outro no lugar.
- Quer mais réplicas? Ele cria.
- Versão nova? Ele troca uma por uma, sem derrubar o serviço.

Esse modelo é o **estado desejado** (desired state) — você descreve *o que quer*, não *como fazer*. O orquestrador fica num loop de reconciliação: "realidade == declaração?" e corrige quando diverge. É a ideia mais importante da fase — e ela reaparece no Kubernetes e na AWS com outros nomes.

## 3.1 Docker Swarm (sessão curta, ~1h)

```bash
docker compose -f local/compose.yml down   # libera recursos
docker swarm init
docker build -t cloud-lab:local app
cd local/swarm
docker stack deploy -c stack.yml lab
docker service ls
docker service ps lab_app
for i in $(seq 1 10); do curl -s localhost:8081/ | grep -o '"host":"[^"]*"'; done
```

(O `for` é o mesmo da fase 1: chama a API 10 vezes e imprime só o campo `host` de cada resposta — você vê o tráfego se revezando entre as réplicas.)

**Experimentos:**
1. **Autocura:** `docker ps`, pegue o ID de um container da app e rode `docker kill <id>`. Rode `docker service ps lab_app` em seguida. O que aconteceu? (O orquestrador viu "3 declaradas, 2 rodando" e criou uma réplica nova em segundos)
2. **Rolling update:** mude `APP_VERSION` para `swarm-v2` no `stack.yml` e rode o `deploy` de novo. Em outra divisão do Ghostty deixe rodando `while true; do curl -s localhost:8081/ | grep -o '"version":"[^"]*"'; sleep 0.5; done` — é um loop infinito: chama a API, imprime só o campo `version`, espera meio segundo (`sleep 0.5`) e recomeça; `Ctrl+C` para parar. Você vai ver as respostas mudando de `swarm-v1` para `swarm-v2` ao vivo. Alguma requisição falhou? (A configuração `start-first` sobe a réplica nova *antes* de derrubar a velha)
3. **Escala:** `docker service scale lab_app=5`

Para sair: `docker stack rm lab && docker swarm leave --force`

> O Swarm é simples e didático, mas quase não é usado hoje. O que vale daqui são os conceitos de estado desejado, réplicas e rolling update — são exatamente os mesmos no Kubernetes e no ECS.

## 3.2 Kubernetes local com kind

O **kind** monta um cluster Kubernetes dentro de containers — perfeito para praticar sem pagar nada.

```bash
cd local/k8s
kind create cluster --name lab --config kind-config.yml
kubectl get nodes
docker build -t cloud-lab:local ../../app
kind load docker-image cloud-lab:local --name lab
kubectl apply -f app.yml
kubectl -n cloud-lab get pods -o wide -w
kubectl -n cloud-lab port-forward svc/app 8082:80
```

Termos novos, em tradução rápida: **pod** = a unidade que roda (o container e seus sidecars); **Deployment** = a declaração do estado desejado ("3 pods assim"); **Service** = o endpoint estável que distribui o tráfego entre os pods; **probes** = os dois tipos de health check — *readiness* ("pode receber tráfego?") e *liveness* ("está viva ou travada?").

**Experimentos:**
1. `kubectl -n cloud-lab delete pod <um-pod>`: o que o Deployment faz? (Ele vê "3 declarados, 2 rodando" e cria outro)
2. Mude `APP_VERSION` no ConfigMap e rode `kubectl apply`. A versão mudou nos pods? Por quê? (dica: variáveis de ambiente só são lidas quando o pod *é criado*. `kubectl -n cloud-lab rollout restart deploy/app` recria os pods)
3. Quebre o `readinessProbe` (troque o path para `/nao-existe`), aplique e veja `kubectl -n cloud-lab rollout status deploy/app`. Graças ao `maxUnavailable: 0`, o serviço caiu ou não? (O pod novo nunca fica Ready → nunca recebe tráfego → os antigos continuam servindo. Do lado de fora, ninguém percebe nada)
4. `kubectl -n cloud-lab rollout undo deploy/app` — o rollback do Deployment
5. `kubectl -n cloud-lab describe pod <pod>`: leia a seção *Events* inteira — é o histórico completo do que aconteceu com aquele pod

Para sair: `kind delete cluster --name lab`

## Tabela para preencher

| Conceito | Compose | Swarm | Kubernetes | ECS (Fase 6) |
|---|---|---|---|---|
| A unidade que roda | container | task | pod | task |
| O estado desejado | service | service | Deployment | task definition + service |
| Quantas réplicas | `--scale` | `replicas` | `replicas` | `desired_count` |
| Quem distribui | nginx | routing mesh | Service | ALB |
| O health check | `HEALTHCHECK` | `HEALTHCHECK` | probes | health check do target group |

## ✅ Pronto quando você conseguir explicar
- o que é "estado desejado" e quem reconcilia a realidade com ele
- a diferença entre liveness (está viva?) e readiness (pode receber tráfego?)
- como o rolling update acontece sem o serviço cair
