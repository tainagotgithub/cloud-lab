# Fase 0 — Preparação

**Objetivo:** deixar a máquina pronta e alinhar o vocabulário básico antes de começar com containers.

## Ferramentas

| Ferramenta | Para quê | Verificar com |
|---|---|---|
| Git | versionar tudo | `git --version` |
| Docker Desktop (ou Docker Engine no Linux) | containers | `docker run hello-world` |
| Python 3.12 | rodar a API fora do container | `python3 --version` |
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

## Primeiro contato com a API (sem Docker)

```bash
cd app
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn src.main:app --reload
```

Teste em outro terminal:

```bash
curl localhost:8000/
curl localhost:8000/health
curl -X POST localhost:8000/notes -H 'content-type: application/json' -d '{"text":"oi"}'
curl localhost:8000/notes
curl localhost:8000/metrics | head -30
```

Abra também `http://localhost:8000/docs`, a documentação que o FastAPI gera sozinho.

## Perguntas

1. Reinicie o uvicorn e liste as notas de novo. Por que sumiram?
2. O que o endpoint `/metrics` mostra? Chame `/error` três vezes e olhe de novo.
3. Rode `pytest -v`. O que cada teste garante?
