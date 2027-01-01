# Fase 1 — Containers

**Objetivo:** empacotar a API numa imagem, entender camadas e rodar a stack completa com compose.

## O que é o Docker, afinal?

Um **container** é um processo comum do Linux — como o seu terminal ou o navegador — mas embrulhado com isolamento: ele tem *o próprio* sistema de arquivos, a própria rede e o próprio pedaço de CPU/memória, e acha que está sozinho na máquina. Não é uma VM: não tem sistema operacional inteiro dentro, por isso sobe em milissegundos e pesa megabytes, não gigabytes.

(O "pulo do gato" no Mac: o Docker Desktop roda uma VM Linux escondida — containers só existem em Linux. Quando algo parecer "perto demais do metal", lembre que tem essa VM no meio.)

As peças que você vai usar:

| Peça | O que faz | Onde você vê |
|---|---|---|
| **Dockerfile** | a receita da imagem, passo a passo | `app/Dockerfile` |
| **imagem** | o resultado do build — imutável, versionada por tag | `docker images` |
| **container** | a imagem *rodando* — nasce, morre, é substituída | `docker ps` |
| **camadas** | cada instrução do Dockerfile vira uma camada reaproveitável (cache) | `docker history` |
| **daemon** | o serviço que de fato constrói e roda tudo | `docker info` |
| **registry** | a "estante" onde imagens moram para serem baixadas | `docker pull/push`, ECR/GHCR nas fases 5-6 |

O ciclo de vida que você vai repetir o curso inteiro:

```
Dockerfile  --build-->  imagem  --run-->  container  --para-->  morre e é substituído
     (receita)         (pacote)           (processo)
```

E a frase que resolve 80% dos problemas: **container não atualiza, container é trocado**. Mudou o código? Rebuild + recriar. Por isso `docker compose up -d --build` é o comando do dia a dia.

## 1.1 Imagem ingênua vs. imagem bem feita

```bash
cd app
docker build -f Dockerfile.simples -t cloud-lab:simples .
docker build -t cloud-lab:multistage .
docker images | grep cloud-lab
```

**Perguntas:**
- Qual é a diferença de tamanho? De onde ela vem? (dica: `python:3.12` vs `python:3.12-slim`)
- `docker history cloud-lab:multistage`: cada linha é uma camada. Qual é a maior?
- Por que o `COPY requirements.txt` vem **antes** do `COPY src`? Mude uma linha de `main.py`, rebuilde as duas imagens e compare o tempo (cache de camadas).
- Por que existe `USER appuser`? Rode `docker run --rm cloud-lab:simples whoami` e `docker run --rm cloud-lab:multistage whoami`.

## 1.2 Rodando um container na mão

```bash
docker run -d --name api -p 8000:8000 cloud-lab:multistage
docker ps                      # repare na coluna STATUS → (healthy)
docker logs -f api
docker exec -it api sh         # "entrar" no container
docker inspect api | less      # procure: IPAddress, Health, Env
docker rm -f api
```

## 1.3 Stack completa com compose

```bash
cd local
cp .env.example .env     # edite as senhas
docker compose up -d --build
docker compose ps
curl localhost:8080/health
# abra também http://localhost:8080/ui no navegador — o painel visual da app
curl -X POST localhost:8080/notes -H 'content-type: application/json' -d '{"text":"persistiu?"}'
docker compose restart app
curl localhost:8080/notes   # e agora, persistiu? por quê?
```

**Perguntas:**
- Abra o `compose.yml`. A app está nas redes `backend` e `monitoring`, e o banco só na `backend`. O que isso impede?
- Por que as portas estão publicadas como `127.0.0.1:8080` e não só `8080`?
- O que o `depends_on: condition: service_healthy` garante? Tire o `condition`, derrube tudo (`docker compose down`) e suba de novo algumas vezes. Alguma vez a app sobe antes do banco?
- `docker compose down` vs `docker compose down -v`: o que cada um apaga?

## 1.4 Teste de carga

```bash
# instale o hey (https://github.com/rakyll/hey) ou o k6
hey -z 30s -c 10 http://localhost:8080/notes
hey -z 30s -c 10 "http://localhost:8080/slow?seconds=0.3"
```

Anote req/s e latência p95. Esses números serão comparados na Fase 2 e na AWS.

## 1.5 Escalar

```bash
docker compose up -d --scale app=3
for i in $(seq 1 10); do curl -s localhost:8080/ | grep -o '"host":"[^"]*"'; done
```

**Pergunta:** quem está distribuindo as requisições entre as 3 réplicas? (dica: veja `local/nginx/default.conf`)

## ✅ Pronto quando você conseguir explicar
- a diferença entre imagem e container
- o que é uma camada e por que a ordem importa
- como a app encontra o banco pelo nome `db`
