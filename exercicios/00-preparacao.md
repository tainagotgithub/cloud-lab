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

## Conceitos para conversar antes de começar (uns 30 min)

- **Cliente e servidor, HTTP:** o que acontece num `curl http://localhost:8080/health`? Método, status code, headers, corpo.
- **Portas:** por que dois programas não podem escutar na mesma porta? O que é `127.0.0.1` e o que é `0.0.0.0`?
- **DNS:** como um nome vira IP. Dentro do Docker existe um DNS próprio: é assim que a app encontra `db`.
- **Variáveis de ambiente:** como configurar um programa sem mudar o código.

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
