# Fase 3 — Orquestração

**Objetivo:** sair de "eu subo containers" para "eu declaro o estado desejado e alguém garante".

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

**Experimentos:**
1. **Autocura:** `docker ps`, pegue o ID de um container da app e rode `docker kill <id>`. Rode `docker service ps lab_app` em seguida. O que aconteceu?
2. **Rolling update:** mude `APP_VERSION` para `swarm-v2` no `stack.yml` e rode o `deploy` de novo. Em outro terminal deixe rodando `while true; do curl -s localhost:8081/ | grep -o '"version":"[^"]*"'; sleep 0.5; done`. Alguma requisição falhou?
3. **Escala:** `docker service scale lab_app=5`

Para sair: `docker stack rm lab && docker swarm leave --force`

> O Swarm é simples e didático, mas quase não é usado hoje. O que importa daqui são os conceitos de estado desejado, réplicas e rolling update, porque são os mesmos no Kubernetes e no ECS.

## 3.2 Kubernetes local com kind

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

**Experimentos:**
1. `kubectl -n cloud-lab delete pod <um-pod>`: o que o Deployment faz?
2. Mude `APP_VERSION` no ConfigMap e rode `kubectl apply`. A versão mudou nos pods? Por quê? (dica: `kubectl -n cloud-lab rollout restart deploy/app`)
3. Quebre o `readinessProbe` (troque o path para `/nao-existe`), aplique e veja `kubectl -n cloud-lab rollout status deploy/app`. Graças ao `maxUnavailable: 0`, o serviço caiu ou não?
4. `kubectl -n cloud-lab rollout undo deploy/app`
5. `kubectl -n cloud-lab describe pod <pod>`: leia a seção *Events* inteira.

Para sair: `kind delete cluster --name lab`

## Tabela para preencher

| Conceito | Compose | Swarm | Kubernetes | ECS (Fase 6) |
|---|---|---|---|---|
| Unidade que roda | container | task | pod | task |
| Definição | service | service | Deployment | task definition + service |
| Nº de cópias | `--scale` | `replicas` | `replicas` | `desired_count` |
| Balanceamento | nginx | routing mesh | Service | ALB |
| Healthcheck | `HEALTHCHECK` | `HEALTHCHECK` | probes | health check do target group |

## ✅ Pronto quando você conseguir explicar
- o que é "estado desejado" e quem fica reconciliando
- a diferença entre liveness e readiness
- como um rolling update evita queda
