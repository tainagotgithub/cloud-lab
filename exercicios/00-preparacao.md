# Fase 0 — Preparação

**Objetivo:** deixar a máquina pronta e nivelar os conceitos que aparecem em todas as fases.

**Docs desta fase:** [curl](https://curl.se/docs/manpage.html) · [códigos de status HTTP (MDN)](https://developer.mozilla.org/pt-BR/docs/Web/HTTP/Status) · [Docker — visão geral](https://docs.docker.com/get-started/overview/)

## Ferramentas

| Ferramenta | Para quê | Verificar com |
|---|---|---|
| Git | guardar todas as versões do trabalho | `git --version` |
| Docker Desktop | containers | `docker run hello-world` |
| Python 3.12 | opcional (a API roda dentro do container) | `python3 --version` |
| Editor (Antigravity ou Neovim) | escrever os arquivos | — |
| kind + kubectl | Kubernetes local (Fase 3) | `kind version` |
| Terraform 1.10+ | infraestrutura como código (Fase 6) | `terraform version` |
| AWS CLI v2 | Fase 6 | `aws --version` |
| Azure CLI | Fase 7 | `az version` |

> Instale o Terraform, a AWS CLI e a Azure CLI só quando chegar nessas fases.

## Terminal e Ghostty — sobrevivência básica

Você vai viver no terminal durante o lab. Vale decorar esses atalhos:

| Atalho | O que faz |
|---|---|
| `⌘ T` | abre uma aba nova |
| `⌘ D` | divide a tela lado a lado — útil para logs de um lado e comandos do outro |
| `⌘ ⇧ D` | divide empilhando (um em cima, outro embaixo) |
| `⌘ N` | janela nova |
| `⌘ W` | fecha a aba/divisão atual |
| `⌘ ⌥ ←/→` | alterna entre as divisões |
| `⌘ ⇧ ←/→` ou `⌘ 1..9` | alterna entre abas |
| `⌘ K` | limpa a tela |
| `Ctrl + C` | interrompe o comando que está rodando |
| `Ctrl + R` | busca no histórico de comandos |
| `seta ↑` | repete o comando anterior |
| `comando <Tab>` | autocompleta |

Dica de layout para o lab: uma aba para a app/logs, uma divisão para `curl` e `hey`, e outra aba para editar arquivos.

## Conceitos base — leia antes de começar

São 4 ideias que aparecem em *todas* as fases. Cada uma tem um mini-teste para fazer no terminal.

### Cliente e servidor, HTTP

A web funciona com programas fazendo **requisições** e recebendo **respostas** — como pedir comida num restaurante:

- Você (o **cliente**, `curl` ou o navegador) faz o pedido
- A cozinha (o **servidor**, nossa app) responde

Toda requisição e toda resposta têm 4 partes. Veja ao vivo:

```bash
curl -v localhost:8000/health
```

- **Método** (`GET`, `POST`…): *o que* você quer. `GET` = "me mostra", `POST` = "guarda isso". Aparece na linha `> GET /health`.
- **Status code**: o resultado. `200` "deu certo", `404` "isso não existe", `500` "o servidor quebrou", `503` "o servidor está de pé, mas uma dependência falhou".
- **Headers**: metadados do pedido/resposta (formato, tipo de conteúdo…). Linhas com `>` são o que você envia, com `<` o que recebe de volta.
- **Corpo**: o conteúdo em si — aqui, um JSON.

Regra prática: *todo problema em cloud cabe numa dessas 4 partes*. "Não conecta de jeito nenhum" e "conectou mas devolveu 500" são falhas em lugares diferentes — saber qual é já é metade do diagnóstico.

### Portas

Se o IP é o prédio, a **porta** é o número do apartamento: `localhost:8000` = máquina `localhost`, processo que escuta na 8000. Duas regras:

- **Uma porta, um processo.** Se o uvicorn já ocupa a `8000`, um container com `-p 8000:...` falha com `port is already allocated`. Por isso às vezes usamos `8001`, `8080`…
- **`127.0.0.1` vs `0.0.0.0`**: publicar em `127.0.0.1:8080` = só processos da sua própria máquina chegam. `0.0.0.0:8080` = qualquer um na sua rede chega — inclusive outras pessoas no Wi-Fi do café. Em cloud, "abrir para o mundo" é exatamente isso (e é proibido no nosso lab).

Teste: `lsof -i :8000` mostra quem está ouvindo na porta agora.

### DNS

Ninguém decora o telefone dos amigos — a gente salva o **nome** na agenda. O DNS é a agenda da internet: você diz `google.com`, ele devolve o IP.

Dentro do Docker existe um DNS interno: na rede do compose, o nome `db` resolve para o IP do container do Postgres automaticamente. Por isso a app fala com `@db:5432` e não com um IP — containers morrem e voltam com IP novo, mas o nome continua igual.

Teste depois que a stack subir: `docker compose exec app python -c "import socket;print(socket.gethostbyname('db'))"` — o DNS do Docker respondendo.

### Variáveis de ambiente

São configurações **injetadas de fora** no processo: mudam o comportamento sem mexer no código. A mesma imagem da app guarda notas na memória ou no Postgres dependendo de uma variável:

```bash
# sem DATABASE_URL → guarda na memória
docker run --rm -e APP_VERSION=teste cloud-lab:local
```

O lab usa variáveis para tudo: `APP_VERSION`, `DATABASE_URL`, `LOG_LEVEL`, senhas no `.env`. Regra de ouro do lab inteiro: **segredos nunca entram no código nem na imagem**.

### Um mapa dos termos que vão aparecer o tempo todo

| Você ouve | É | Pense como |
|---|---|---|
| imagem | a app empacotada e imutável, pronta para rodar | o instalador / o molde |
| container | uma imagem em execução | a instância viva criada a partir do molde |
| volume | um diretório persistente plugado no container | o HD externo que sobrevive à troca do container |
| rede | a rede privada entre os containers | condomínio fechado: quem está dentro se acha pelo nome |
| porta publicada | a porta do container exposta para você | a entrada de visitantes |
| healthcheck | uma checagem automática a cada X segundos | o exame periódico |

A diferença imagem↔container é a mais importante do curso: **mudou o código → gera outra imagem → sobe um container novo**. O container velho nunca "atualiza" — ele é substituído.

## Primeiro contato com a API

```bash
docker build -t cloud-lab:local app
docker run -d --name api -p 8000:8000 cloud-lab:local
docker logs -f api    # Ctrl+C sai, o container continua rodando
```

Teste em outro terminal (ou numa divisão do Ghostty):

```bash
curl localhost:8000/
curl localhost:8000/health
curl -X POST localhost:8000/notes -H 'content-type: application/json' -d '{"text":"oi"}'
curl localhost:8000/notes
curl localhost:8000/metrics | head -30
```

Abra também no navegador:

- `http://localhost:8000/docs` — a documentação interativa que o FastAPI gera sozinho a partir do código
- `http://localhost:8000/ui` — o painel do lab: crie notas, dispare `/slow` e `/error` e veja latência e erros mudando na hora. São as mesmas rotas, só que com interface

## Conceito: CRUD

Quase todo sistema que guarda dados implementa as mesmas 4 operações — criar, ler, atualizar e apagar. O nome disso é **CRUD** (**C**reate, **R**ead, **U**pdate, **D**elete), e cada uma tem um método HTTP que combina:

| Operação | Método HTTP | No lab |
|---|---|---|
| **C**reate | `POST /notes` | feito |
| **R**ead | `GET /notes` | feito |
| **U**pdate | `PUT /notes/{id}` ou `PATCH` | falta |
| **D**elete | `DELETE /notes/{id}` | falta |

O `/notes` do lab é um CRUD parcial — só criar e listar, de propósito, para o código caber numa página.

**Desafio opcional:** complete o CRUD você mesma. Em `src/main.py`, adicione `PUT /notes/{id}` (atualiza o texto) e `DELETE /notes/{id}` (apaga), imitando `create_note` e `list_notes`. No `MemoryStorage` são umas 6 linhas cada. E escreva um teste novo para cada rota — é assim que se confirma que funciona: código novo, teste novo.

Pergunta para refletir: por que `POST` cria e `PUT` atualiza, e não o contrário? (Dica: `PUT` é idempotente — enviar 2 vezes produz o mesmo resultado; `POST` não é — enviar 2 vezes cria 2 recursos. Teste no terminal!)

## Como os testes funcionam

```bash
docker build --target test -t cloud-lab:test app
docker run --rm cloud-lab:test
```

Os testes rodam **dentro de um container de teste**, num estágio separado do Dockerfile (`--target test`): as ferramentas de teste (pytest, httpx) ficam só nessa imagem e nunca vão para a de produção. Você verá 6 testes passando.

Abra `tests/test_api.py` — tem ~40 linhas e todos seguem o mesmo esqueleto de "faz uma requisição, confere a resposta":

```python
client = TestClient(app)   # sobe a app dentro do processo de teste, sem servidor e sem porta

def test_health_memory():
    r = client.get("/health")          # 1. faz a requisição
    assert r.status_code == 200        # 2. confere: deveria vir 200
    assert r.json() == {"status": "ok"}
```

Três ideias para guardar:

- **`TestClient`** roda a app *dentro do próprio teste*. Não precisa de servidor nem de porta livre — por isso roda em ~0.2s e se comporta igual no seu Mac e no runner do GitHub.
- **Um teste = um contrato de comportamento.** Se alguém mudar o código e quebrar o contrato, o teste falha na hora.
- **`assert` é a checagem.** A linha `r = client.get(...)` só executa a chamada; o teste vale pelo `assert` que valida.

O que cada teste garante:

| Teste | O comportamento que ele protege |
|---|---|
| `test_root` | a API responde e se identifica (nome, versão, hostname, storage) |
| `test_health_memory` | sem banco configurado, `/health` retorna ok |
| `test_notes_roundtrip` | uma nota criada via POST aparece no GET |
| `test_error_always_fails_with_rate_1` | `rate=1` sempre falha — a simulação de erro funciona |
| `test_error_never_fails_with_rate_0` | `rate=0` nunca falha — a simulação não solta erro sem permissão |
| `test_metrics_exposed` | `/metrics` existe e expõe `http_requests_total` (o que o Prometheus lê) |

Experimento: quebre o contrato de propósito. Mude `"status": "ok"` para `"status": "up"` em `src/main.py`, rebuilde a imagem de teste, rode de novo e veja qual teste falha — depois desfaça. Esse ciclo "mudei → teste falhou → entendi o contrato" é exatamente o que a CI vai fazer sozinha na Fase 5.

## Perguntas

1. Rode `docker restart api` e liste as notas de novo. Por que sumiram?
2. O que o endpoint `/metrics` mostra? Chame `/error` três vezes e olhe de novo.
