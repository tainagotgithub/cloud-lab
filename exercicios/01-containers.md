# Fase 1 — Containers

**Objetivo:** empacotar a API numa imagem, entender como ela é construída e subir a stack inteira com um comando só.

**Docs desta fase:** [Dockerfile reference](https://docs.docker.com/reference/dockerfile/) · [docker build](https://docs.docker.com/reference/cli/docker/image/build/) · [docker run](https://docs.docker.com/reference/cli/docker/container/run/) · [Compose file](https://docs.docker.com/reference/compose-file/) · [hey](https://github.com/rakyll/hey)

## O que é o Docker, afinal?

Um **container** é um processo comum do Linux — como o seu terminal ou o navegador — mas isolado: ele tem *o próprio* sistema de arquivos, a própria rede e um limite próprio de CPU/memória. Não é uma máquina virtual: não carrega um computador inteiro dentro, por isso sobe em milissegundos e pesa megabytes, não gigabytes.

(Detalhe de Mac: containers só existem em Linux, então o Docker Desktop roda uma VM Linux nos bastidores. Se algum comportamento parecer estranho, lembre que ela está lá.)

As peças que você vai usar o tempo todo:

| Peça | O que faz | Onde você vê |
|---|---|---|
| **Dockerfile** | a receita da imagem, passo a passo | `app/Dockerfile` |
| **imagem** | a app empacotada e imutável | `docker images` |
| **container** | a imagem *rodando*: uma instância viva | `docker ps` |
| **camadas** | cada instrução da receita vira uma camada reaproveitável (é o cache!) | `docker history` |
| **daemon** | o serviço que de fato constrói e roda tudo | `docker info` |
| **registry** | o repositório onde imagens ficam guardadas para download | `docker pull/push`, ECR/GHCR nas fases 5-6 |

O ciclo que você vai repetir o curso inteiro:

```
Dockerfile  --build-->  imagem  --run-->  container  --morre-->  é substituído
 (receita)            (pacote)          (instância)
```

E a frase que resolve 80% dos problemas: **container não atualiza, container é trocado**. Mudou o código? Rebuild + recriar. Por isso `docker compose up -d --build` é o comando do dia a dia.

## 1.1 Imagem simples vs. imagem multi-stage

```bash
cd app
docker build -f Dockerfile.simples -t cloud-lab:simples .
docker build -t cloud-lab:multistage .
docker images | grep cloud-lab
```

**Perguntas:**
- Qual é a diferença de tamanho? De onde ela vem? (dica: `python:3.12` traz o toolchain completo; `python:3.12-slim` só o necessário para rodar)
- `docker history cloud-lab:multistage`: cada linha é uma camada. Qual é a maior?
- Por que o `COPY requirements.txt` vem **antes** do `COPY src`? Mude uma linha de `main.py`, rebuilde as duas imagens e compare o tempo. (dica: o Docker só refaz as camadas a partir da primeira que mudou — o que muda pouco fica no início da receita, o que muda sempre fica no fim)
- Por que existe `USER appuser`? Rode `docker run --rm cloud-lab:simples whoami` e `docker run --rm cloud-lab:multistage whoami`. (dica: se alguém comprometer o container, fica com os privilégios de quem estiver lá dentro — melhor que seja um usuário sem poderes)

## 1.2 Rodando um container na mão

```bash
docker run -d --name api -p 8000:8000 cloud-lab:multistage
docker ps                      # repare na coluna STATUS → (healthy)
docker logs -f api             # o log do container (Ctrl+C sai, ele segue rodando)
docker exec -it api sh         # abre um shell dentro do container
docker inspect api | less      # a ficha completa: IPAddress, Health, Env
docker rm -f api               # mata e remove o container
```

## 1.3 A stack inteira com compose

Um container sozinho é pouco. O **compose** declara a stack inteira num arquivo: app, banco, proxy (nginx) e monitoramento — quem conversa com quem, quem depende de quem.

```bash
cd local
cp .env.example .env     # preencha as duas senhas
docker compose up -d --build
docker compose ps
curl localhost:8080/health
# abra também http://localhost:8080/ui no navegador — a interface da app
curl -X POST localhost:8080/notes -H 'content-type: application/json' -d '{"text":"persistiu?"}'
docker compose restart app
curl localhost:8080/notes   # e agora, persistiu? por quê?
```

**Repare: como a app acha o banco?** Abra o `compose.yml` e procure a linha `DATABASE_URL` da app — ela aponta para `@db:5432`, sem nenhum IP. `db` é o **nome do serviço** do Postgres no arquivo, e o DNS interno do Docker resolve esse nome para o IP do container automaticamente (releia "DNS" na fase 0). Veja ao vivo:

```bash
docker compose exec app python -c "import socket;print(socket.gethostbyname('db'))"
```

Por que usar nome e não IP? Porque o IP do container muda a cada restart — o nome `db` é estável. É a mesma razão pela qual você usa o nome dos sites em vez de decorar IPs.

**Perguntas:**
- A app está nas redes `backend` e `monitoring`, mas o banco só no `backend`. O que isso impede? (dica: o Prometheus tentaria acessar o banco e nem consegue resolver o nome)
- Por que as portas são publicadas como `127.0.0.1:8080` e não só `8080`? (releia "Portas" na fase 0)
- O que o `depends_on: condition: service_healthy` garante? (dica: a app só sobe depois que o healthcheck do banco passa. Remova o `condition`, derrube tudo com `docker compose down` e suba de novo algumas vezes — alguma vez a app sobe antes do banco?)
- `docker compose down` vs `docker compose down -v`: o que cada um apaga? (dica: um preserva o volume `db-data`; o outro apaga junto)

## 1.4 Teste de carga

```bash
# o hey é uma ferramenta de benchmark HTTP (brew install hey)
# -z = por quanto tempo   -c = quantas conexões simultâneas
hey -z 30s -c 10 http://localhost:8080/notes
hey -z 30s -c 10 "http://localhost:8080/slow?seconds=0.3"
```

Anote req/s e latência p95. Esses números voltam na Fase 2 e na AWS — é assim que se prova "ficou mais rápido" em vez de "parece mais rápido".

## 1.5 Escalar — mais réplicas do mesmo container

```bash
docker compose up -d --scale app=3
for i in $(seq 1 10); do curl -s localhost:8080/ | grep -o '"host":"[^"]*"'; done
```

Decifrando a linha do `for`, pedaço por pedaço:

- `for i in $(seq 1 10)` — repete o que vem depois 10 vezes (`seq 1 10` gera os números 1 a 10; a variável `i` nem é usada, só serve para contar)
- `curl -s localhost:8080/` — chama a API em silêncio (`-s` esconde a barra de progresso)
- `|` — o pipe: manda a saída do `curl` como entrada do próximo comando
- `grep -o '"host":"[^"]*"'` — o `-o` imprime só o trecho que casa com o padrão. `"host":"[^"]*"` quer dizer: o texto `"host":"` seguido de qualquer coisa que não seja aspas, até a próxima `"` — ou seja, só o valor do host, em vez do JSON inteiro
- `; done` — fecha o loop

Resultado: 10 linhas, uma por resposta — e os hosts aparecem se revezando, porque cada uma veio de uma das 3 réplicas. (Em http://localhost:8080/ui, recarregue e veja o hostname mudando.)

**Pergunta:** quem está distribuindo os pedidos entre as 3 réplicas? (dica: veja `local/nginx/default.conf` — o nginx resolve o nome `app` no DNS do Docker e repassa um pedido para cada endereço)

## ✅ Pronto quando você conseguir explicar
- a diferença entre imagem e container
- o que é uma camada e por que a ordem do Dockerfile importa (cache!)
- como a app acha o banco pelo nome `db` (o DNS interno do Docker)
