# cloud-lab

A regra principal: **é uma aplicação só, do começo ao fim**. Cada fase adiciona uma camada nova em volta da mesma API — você nunca precisa aprender um projeto novo, só a ferramenta nova.

## Subindo a aplicação

Tudo roda em Docker — não precisa instalar Python nem nada na máquina além do Docker Desktop.

**Só a API:**

```bash
docker build -t cloud-lab:local app
docker run -d --name api -p 8000:8000 cloud-lab:local
```

→ http://localhost:8000/ui · http://localhost:8000/docs

**A stack completa** (app + banco de dados + nginx + Grafana e Prometheus):

```bash
cd local
cp .env.example .env     # preencha as duas senhas
docker compose up -d --build
```

| Onde | URL |
|---|---|
| Painel da app | http://localhost:8080/ui |
| API (atrás do nginx) | http://localhost:8080 |
| Grafana | http://localhost:3000 (admin + senha do `.env`) |
| Prometheus | http://localhost:9090 |
| Alertmanager | http://localhost:9093 |

Para desligar tudo: `docker compose down` (mantém os dados) · `docker compose down -v` (**apaga tudo, inclusive as notas**).

## Documentação do lab

Os exercícios ficam em `site/` como páginas interativas (checklists que salvam progresso, botão de copiar nos comandos). Para abrir de novo depois de fechar a aba:

- **Clique duplo** em `abrir-docs.command` na pasta do projeto, ou
- `open site/index.html` no terminal, ou
- abra o arquivo `site/index.html` direto no Finder

Se editar os `.md` em `exercicios/`, regenere o site com `python3 tools/build_site.py`.

## O mapa da jornada

| Fase | O que você aprende | Onde | Custa? |
|---|---|---|---|
| [0](exercicios/00-preparacao.md) | as ferramentas, como a internet conversa (HTTP), portas, DNS | seu Mac | grátis |
| [1](exercicios/01-containers.md) | empacotar a app numa imagem, subir a stack inteira | seu Mac | grátis |
| [2](exercicios/02-observabilidade.md) | enxergar o que a app está fazendo: métricas, dashboards e alertas | seu Mac | grátis |
| [3](exercicios/03-orquestracao.md) | um orquestrador que garante que a app nunca fique fora do ar | seu Mac | grátis |
| [4](exercicios/04-quebra-e-conserta.md) | investigar incidentes: alguém quebra, você acha a causa | seu Mac | grátis |
| [5](exercicios/05-ci.md) | CI no GitHub: testes e build automáticos a cada mudança | GitHub | grátis |
| [6](exercicios/06-aws.md) | a app rodando na AWS, com infraestrutura em código (Terraform) | AWS | créditos |
| [7](exercicios/07-azure.md) | a mesma app na Azure — mesmas ideias, outros nomes | Azure | créditos |

Sugestão de ritmo: 1 a 2 sessões por fase. As fases 0 a 5 são de graça e podem durar semanas. **Só crie as contas de nuvem nas fases 6 e 7** — os créditos gratuitos têm validade.

## O que tem dentro

```
cloud-lab/
├── app/                        # a API + Dockerfile + testes
├── local/
│   ├── compose.yml             # a stack inteira num arquivo só
│   ├── observability/          # métricas, dashboards, alertas
│   ├── swarm/stack.yml
│   └── k8s/                    # o Kubernetes local (kind) e seus manifests
├── infra/
│   ├── aws/bootstrap/          # a base na AWS (1x, da sua máquina)
│   ├── aws/app/                # a infra da app na AWS (aplicada pela CI)
│   ├── azure/bootstrap/        # idem na Azure
│   └── azure/app/              # idem
├── .github/workflows/          # CI/CD: testar, buildar, deploy, destroy
└── exercicios/                 # um roteiro por fase
```

## A API

| Rota | O que faz |
|---|---|
| `GET /` | retorna versão, hostname (para ver o balanceamento entre réplicas) e o storage em uso |
| `GET /ui` | interface visual: criar notas, gerar erro/latência, ver saúde e latência ao vivo |
| `GET /health` | `200` se está tudo bem, `503` se o banco está fora |
| `GET /metrics` | métricas para o Prometheus (bloqueada no nginx de propósito) |
| `GET/POST /notes` | cria e lista notas — o C e o R do CRUD (conceito na [fase 0](exercicios/00-preparacao.md)). Onde elas ficam? A app decide pelo `DATABASE_URL`: com a variável → Postgres; sem ela → memória (na nuvem, para não pagar banco gerenciado) |
| `GET /slow?seconds=N` | responde devagar de propósito, para observar o efeito |
| `GET /error?rate=0.3` | falha em 30% das vezes, para observar o efeito |

## Regras de segurança do lab (que valem para a vida)

- **Nenhuma credencial de longa duração.** A CI se autentica nas nuvens com identidade temporária (OIDC), não com access keys.
- **Menor privilégio.** A role da AWS só pode mexer nos recursos do lab. Na Azure, só no resource group do lab.
- **Nada aberto para o mundo.** O load balancer só aceita os IPs que você listar — e o Terraform se recusa a aplicar `0.0.0.0/0`.
- **Segredos fora do git.** `.env` e `*.tfvars` nunca são commitados.
- **Alerta de gasto.** As duas nuvens avisam por e-mail se a conta passar do limite.
