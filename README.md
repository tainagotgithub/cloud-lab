# cloud-lab ☁️

A regra principal: **é uma aplicação só, do começo ao fim**. Cada fase adiciona uma camada em volta da mesma API, então a energia vai para a camada nova e não para entender um projeto novo.

## Subindo a aplicação

Tudo roda em Docker — não precisa instalar Python nem nada na máquina além do Docker Desktop.

**Só a API:**

```bash
docker build -t cloud-lab:local app
docker run -d --name api -p 8000:8000 cloud-lab:local
```

→ http://localhost:8000/ui · http://localhost:8000/docs

**Stack completa** (app + Postgres + nginx + Grafana + Prometheus):

```bash
cd local
cp .env.example .env     # preencha as duas senhas
docker compose up -d --build
```

| Onde | URL |
|---|---|
| Painel da app | http://localhost:8080/ui |
| API (via nginx) | http://localhost:8080 |
| Grafana | http://localhost:3000 (admin + senha do `.env`) |
| Prometheus | http://localhost:9090 |
| Alertmanager | http://localhost:9093 |

Para derrubar tudo: `docker compose down` (mantém os dados) · `docker compose down -v` (**apaga os dados**).

## Documentação do lab

Os exercícios ficam em `site/` como páginas interativas (checklists, copiar comandos, progresso salvo no navegador). Para abrir de novo depois de fechar a aba:

- **Clique duplo** em `abrir-docs.command` na raiz do projeto, ou
- `open site/index.html` no terminal, ou
- abra o arquivo `site/index.html` direto no Finder

Se editar os `.md` em `exercicios/`, regenere o site com `python3 tools/build_site.py`.

## Roteiro

| Fase | Tema | Onde | Custo |
|---|---|---|---|
| [0](exercicios/00-preparacao.md) | Ferramentas, HTTP, portas, primeiro contato com a API | local | grátis |
| [1](exercicios/01-containers.md) | Dockerfile, camadas, compose, escala | local | grátis |
| [2](exercicios/02-observabilidade.md) | Prometheus, PromQL, Grafana, alertas | local | grátis |
| [3](exercicios/03-orquestracao.md) | Swarm (rápido) e Kubernetes com kind | local | grátis |
| [4](exercicios/04-quebra-e-conserta.md) | Investigação de incidentes | local | grátis |
| [5](exercicios/05-ci.md) | GitHub Actions: testes, build, scan | GitHub | grátis |
| [6](exercicios/06-aws.md) | Terraform + ECS Fargate + ALB + OIDC | AWS | créditos |
| [7](exercicios/07-azure.md) | Terraform + Container Apps + OIDC | Azure | créditos |

Sugestão de ritmo: 1 a 2 sessões por fase. As fases 0 a 5 podem levar semanas sem gastar nada. **Só crie as contas de nuvem quando chegar nas fases 6 e 7**, porque os créditos têm prazo.

## Estrutura

```
cloud-lab/
├── app/                        # API FastAPI + Dockerfile (multi-stage) + testes
├── local/
│   ├── compose.yml             # app + postgres + nginx + prometheus + grafana + alertmanager + cadvisor
│   ├── observability/          # configs, alertas e dashboard RED provisionado
│   ├── swarm/stack.yml
│   └── k8s/                    # kind + manifests
├── infra/
│   ├── aws/bootstrap/          # state S3, ECR, OIDC do GitHub, role, budget (1x, da máquina)
│   ├── aws/app/                # VPC, ALB, ECS Fargate (pela CI)
│   ├── azure/bootstrap/        # state, ACR, identidade, app registration OIDC, budget (1x)
│   └── azure/app/              # Log Analytics, Container Apps (pela CI)
├── .github/workflows/
│   ├── ci.yml                  # lint, testes, build, Trivy, terraform validate
│   ├── aws.yml                 # plan no PR; apply/destroy manual
│   ├── azure.yml               # idem
│   └── nightly-destroy.yml     # derruba tudo à meia-noite (rede de segurança)
└── exercicios/                 # um roteiro por fase
```

## A API

| Rota | O que faz |
|---|---|
| `GET /` | versão, hostname (para ver o balanceamento), tipo de storage |
| `GET /ui` | painel visual: notas, botões de erro/lentidão, saúde e latência ao vivo |
| `GET /health` | 200 se ok, 503 se o banco estiver fora |
| `GET /metrics` | métricas Prometheus (não exposto pelo nginx nem pelo ALB) |
| `GET/POST /notes` | cria e lista notas — o C e o R do CRUD (conceito na [fase 0](exercicios/00-preparacao.md)). Onde elas ficam? A app decide pelo `DATABASE_URL`: com a variável → Postgres (compose local); sem ela → memória (nuvem, para não pagar banco gerenciado) |
| `GET /slow?seconds=N` | simula latência |
| `GET /error?rate=0.3` | simula erro 500 em 30% das chamadas |

## Princípios de segurança do lab (que valem para a vida)

- **Nenhuma credencial de longa duração.** A CI autentica na AWS e na Azure via OIDC. Não existe access key nem client secret em lugar nenhum.
- **Menor privilégio.** A role da CI na AWS só mexe nos serviços do lab, na região do lab, e só cria roles com prefixo `cloud-lab-ecs-*`. Na Azure, `Contributor` só no resource group da app.
- **Nada aberto para a internet inteira.** ALB e Container Apps aceitam só os IPs em `ALLOWED_CIDRS`, e o Terraform recusa `0.0.0.0/0`.
- **Segredos fora do git.** `.env`, `*.tfvars` e state estão no `.gitignore`.
- **Alerta de orçamento** nas duas nuvens, criado no bootstrap.

