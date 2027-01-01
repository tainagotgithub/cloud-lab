# Fase 0 — Preparação

**Objetivo:** deixar a máquina pronta e alinhar o vocabulário básico antes de começar com containers.

## Ferramentas

| Ferramenta | Para quê | Verificar com |
|---|---|---|
| Git | versionar tudo | `git --version` |
| Docker Desktop (ou Docker Engine no Linux) | containers | `docker run hello-world` |
| Python 3.12 | opcional (a API roda dentro do container) | `python3 --version` |
| Editor (Antigravity ou Neovim) | editor | — |
| kind + kubectl | Kubernetes local (Fase 3) | `kind version` |
| Terraform 1.10+ | IaC (Fase 6) | `terraform version` |
| AWS CLI v2 | Fase 6 | `aws --version` |
| Azure CLI | Fase 7 | `az version` |

> Instale o Terraform, a AWS CLI e a Azure CLI só quando chegar nessas fases.

## Terminal e Ghostty — sobrevivência básica

Você vai viver no terminal. Vale decorar esses atalhos do Ghostty (e do macOS):

| Atalho | O que faz |
|---|---|
| `⌘ T` | nova aba na mesma janela |
| `⌘ D` | divide o painel verticalmente (lado a lado) — ótimo para `hey` de um lado e `docker logs -f` do outro |
| `⌘ ⇧ D` | divide horizontalmente |
| `⌘ N` | nova janela |
| `⌘ W` | fecha aba/painel atual |
| `⌘ ⌥ ←/→` | pula entre painéis divididos |
| `⌘ ⇧ ←/→` ou `⌘ 1..9` | alterna entre abas |
| `⌘ K` | limpa a tela |
| `Ctrl + C` | mata o comando que está rodando |
| `Ctrl + R` | busca no histórico de comandos (digite um pedaço e ele acha) |
| `⌥ Click` | move o cursor para onde clicou |
| `seta ↑` | comando anterior |
| `comando <Tab>` | autocompletar |

Dica de ouro para o lab: uma aba para a app/logs, um painel dividido para `curl` e `hey`, e outra aba para editar arquivos.

## Conceitos base — leia antes de começar

São 4 ideias que aparecem em *todas* as fases. Cada uma tem um mini-teste para fazer no terminal.

### Cliente e servidor, HTTP

Tudo que você vai fazer é um programa pedindo algo para outro por HTTP. Sempre os mesmos 4 elementos:

```bash
curl -v localhost:8000/health
```

- **Método** (`GET`, `POST`…): o *tipo* de ação. `curl -v` mostra na linha `> GET /health`.
- **Status code**: a resposta-resumo. `200` ok, `404` não existe, `500` o servidor quebrou, `503` "estou aqui mas minha dependência não".
- **Headers**: etiquetas da conversa (`content-type`, `host`…). As linhas com `>` são o que você envia, com `<` o que recebe.
- **Corpo**: o conteúdo — aqui, o JSON.

Regra mental: *todo problema em cloud vira uma dessas 4 caixinhas*. "Não conecta" ≠ "retornou 500" — são falhas em lugares diferentes.

### Portas

Uma porta é um "apartamento" do endereço IP: `localhost:8000` = máquina `localhost`, apartamento 8000. Duas regras:

- **Uma porta por IP só aceita um processo.** Se o uvicorn já ocupa `8000`, um container com `-p 8000:...` falha com `port is already allocated`. É por isso que às vezes usamos `8001`, `8080`…
- **`127.0.0.1` vs `0.0.0.0`**: publicar em `127.0.0.1:8080` = só a sua máquina alcança. `0.0.0.0:8080` (ou só `8080`) = qualquer um na sua rede alcança — inclusive o Wi-Fi do café. Em cloud, "security group aberto para o mundo" é exatamente isso.

Teste: `lsof -i :8000` mostra quem está ouvindo a porta agora.

### DNS

Ninguém decora IP; a gente usa **nome**. O DNS é a agenda telefônica que traduz `google.com` → `142.250.x.x`.

O Docker tem um DNS interno: dentro da rede do compose, o nome `db` vira o IP do container do Postgres automaticamente. É por isso que o `DATABASE_URL` usa `@db:5432` e não um IP — containers morrem e voltam com IP novo, mas o nome continua o mesmo.

Teste depois que a stack subir: `docker compose exec app python -c "import socket;print(socket.gethostbyname('db'))"` — o DNS do Docker respondendo.

### Variáveis de ambiente

Configuração que mora *fora* do código. A mesma imagem roda em memória ou com Postgres dependendo de uma variável:

```bash
# sem DATABASE_URL → storage memory
docker run --rm -e APP_VERSION=teste cloud-lab:local
```

O lab usa isso para tudo: `APP_VERSION`, `DATABASE_URL`, `LOG_LEVEL`, senhas no `.env`. Regra de ouro que o lab inteiro pratica: **segredo e configuração nunca entram no código nem na imagem**.

### Um mapa dos atores que você vai ver o tempo todo

| Você ouve | É | Analogia |
|---|---|---|
| imagem | a receita empacotada da app (binário + libs), imutável | o bolo assado e embalado |
| container | um processo rodando a partir de uma imagem | a fatia servida do bolo |
| volume | disco persistente plugado num container | o HD externo que sobrevive ao reboot |
| rede | o "Wi-Fi privado" entre containers | condomínio: quem está dentro se fala pelo nome |
| porta publicada | a porta do container aberta para a sua máquina | a portaria que repassa visita |
| healthcheck | teste periódico "está bem?" dentro do container | o oxímetro do serviço |

A diferença imagem↔container é a mais importante do curso: **você muda código → rebuild da imagem → container novo**. O container antigo nunca "atualiza" — é substituído.

## Primeiro contato com a API

```bash
docker build -t cloud-lab:local app
docker run -d --name api -p 8000:8000 cloud-lab:local
docker logs -f api    # Ctrl+C sai, o container continua rodando
```

Teste em outro terminal:

```bash
curl localhost:8000/
curl localhost:8000/health
curl -X POST localhost:8000/notes -H 'content-type: application/json' -d '{"text":"oi"}'
curl localhost:8000/notes
curl localhost:8000/metrics | head -30
```

Abra também:

- `http://localhost:8000/docs` — a documentação que o FastAPI gera sozinho a partir do código
- `http://localhost:8000/ui` — o painel visual do lab: crie notas, clique nos botões de `/slow` e `/error` e veja a latência e os erros em tempo real. É o mesmo conjunto de rotas, só que dá para *ver*

## Conceito: CRUD

Quase toda aplicação com dados faz as mesmas 4 operações — criar, ler, atualizar e apagar. O nome disso é **CRUD** (**C**reate, **R**ead, **U**pdate, **D**elete), e a graça é que cada uma tem um método HTTP "natural":

| Operação | Método HTTP | No lab |
|---|---|---|
| **C**reate | `POST /notes` | ✅ implementado |
| **R**ead | `GET /notes` | ✅ implementado |
| **U**pdate | `PUT /notes/{id}` ou `PATCH` | ❌ falta |
| **D**elete | `DELETE /notes/{id}` | ❌ falta |

O `/notes` do lab é um "meio CRUD" — só C e R, de propósito, para o código caber em uma página.

**Desafio opcional:** complete o CRUD você mesma. Em `src/main.py`, adicione `PUT /notes/{id}` (atualiza o texto) e `DELETE /notes/{id}` (apaga), olhando como `create_note` e `list_notes` são feitos. No `MemoryStorage` são umas 6 linhas cada. Depois escreva um teste novo para cada rota — é o jeito "de verdade" de confirmar que funciona: código novo, teste novo.

Pergunta para mastigar: por que `POST` cria e `PUT` atualiza, e não o contrário? (Dica: `PUT` é *idempotente* — mandar duas vezes dá o mesmo resultado; `POST` manda duas vezes, cria duas notas. Teste no terminal!)

## Como os testes funcionam

```bash
docker build --target test -t cloud-lab:test app
docker run --rm cloud-lab:test
```

Os testes executam **dentro de um container**, num estágio separado da imagem (`--target test`): as dependências de dev (pytest, httpx) ficam nessa imagem e nunca chegam à de produção. Você verá 6 testes passando. Abra `tests/test_api.py` — ele tem ~40 linhas e segue sempre o mesmo esqueleto:

```python
client = TestClient(app)   # sobe a app em memória, sem uvicorn, sem porta

def test_health_memory():
    r = client.get("/health")          # 1. agir: faz a chamada HTTP
    assert r.status_code == 200        # 2. conferir: o que devia acontecer?
    assert r.json() == {"status": "ok"}
```

Três ideias para fixar:

- **`TestClient`** roda a app *dentro do processo de teste*. Não precisa de servidor nem de porta livre — por isso os testes rodam em ~0.2s e funcionam igual na sua máquina e na CI.
- **Um teste = um comportamento prometido.** Se alguém mudar o código e quebrar a promessa, o teste grita.
- **`assert` é a checagem.** A linha `r = client.get(...)` só monta a cena; o teste vale pelo `assert`.

O que cada um garante:

| Teste | Promessa que ele protege |
|---|---|
| `test_root` | a API responde e se identifica (app, versão, host, storage) |
| `test_health_memory` | sem banco configurado, `/health` diz que está tudo bem |
| `test_notes_roundtrip` | uma nota criada via POST aparece no GET (ida e volta inteira) |
| `test_error_always_fails_with_rate_1` | `rate=1` sempre quebra — o simulador de erro funciona |
| `test_error_never_fails_with_rate_0` | `rate=0` nunca quebra — o simulador não vaza erro quando não pedido |
| `test_metrics_exposed` | `/metrics` existe e expõe `http_requests_total` (o que o Prometheus lê) |

Experimento: quebre a promessa de propósito. Mude `"status": "ok"` para `"status": "up"` em `src/main.py`, rebuilde a imagem de teste, rode de novo e veja qual teste reclama — depois desfaça. Esse ciclo "mudei → teste gritou → entendi o contrato" é exatamente o que a CI vai fazer automaticamente na Fase 5.

## Perguntas

1. Rode `docker restart api` e liste as notas de novo. Por que sumiram?
2. O que o endpoint `/metrics` mostra? Chame `/error` três vezes e olhe de novo.
