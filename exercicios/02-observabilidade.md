# Fase 2 — Observabilidade

**Objetivo:** entender métricas, consultas, dashboards e alertas montando tudo na mão, sem ferramenta paga.

Com a stack do compose no ar:
- Prometheus → http://localhost:9090
- Grafana → http://localhost:3000 (usuário `admin`, senha do `.env`)
- Alertmanager → http://localhost:9093

## 2.1 Como a métrica chega até o gráfico

1. A app expõe `/metrics` (texto puro). Veja com `docker compose exec app python -c "import urllib.request;print(urllib.request.urlopen('http://localhost:8000/metrics').read().decode()[:1500])"`
2. O Prometheus **puxa** (scrape) essas métricas a cada 15 s. Em http://localhost:9090/targets os alvos devem aparecer como `UP`.
3. O Grafana **consulta** o Prometheus com PromQL.

**Pergunta:** o modelo do Prometheus é *pull*. O Datadog Agent, por exemplo, coleta localmente e *empurra* para a nuvem. Qual é a vantagem de cada um?

## 2.2 PromQL na prática

No Prometheus (aba *Graph*), gere tráfego — com `hey -z 2m -c 5 http://localhost:8080/notes` em outro terminal, ou clicando nos botões do painel `http://localhost:8080/ui` — e rode:

```promql
http_requests_total
rate(http_requests_total[1m])
sum by (path) (rate(http_requests_total[1m]))
sum(rate(http_requests_total{status=~"5.."}[1m])) / sum(rate(http_requests_total[1m]))
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))
```

**Perguntas:**
- Por que `http_requests_total` só sobe? O que o `rate()` faz com ele?
- O que é um *histogram*? Por que não dá para calcular p95 a partir de uma média?

## 2.3 Dashboard RED

Abra o dashboard **cloud-lab — RED** (já provisionado). RED = **R**ate, **E**rrors, **D**uration, o básico para qualquer serviço.

Exercício: criar um painel novo, **do zero**, com "req/s só do `/notes`, separado por status". Depois exporte o JSON e compare com `local/observability/grafana/dashboards/cloud-lab.json`.

## 2.4 Alertas

Veja `local/observability/prometheus/alerts.yml`. Agora provoque cada um:

```bash
# HighErrorRate
hey -z 3m -c 5 "http://localhost:8080/error?rate=0.3"

# HighLatencyP95
hey -z 4m -c 5 "http://localhost:8080/slow?seconds=1.5"

# AppDown
docker compose stop app
```

Acompanhe em http://localhost:9090/alerts os estados `inactive → pending → firing` e depois no Alertmanager.

**Perguntas:**
- Para que serve o `for: 1m`? O que aconteceria sem ele?
- O alerta `AppDown` dispara quando a app **para**. E se a app estiver rodando mas o **banco** cair? (teste: `docker compose stop db`, olhe `/health` e os alertas). Escreva um alerta novo para esse caso.

## 2.5 Extra: notificação de verdade

Crie um webhook no Discord/Slack/Telegram e configure como receiver no `alertmanager.yml`.
⚠️ A URL do webhook é um segredo: não commite. Pesquise `url_file` no Alertmanager.

## 2.6 Extra: comparar com Datadog

Se quiser ver a mesma coisa numa ferramenta comercial: crie um trial do Datadog, suba o agent como mais um serviço no compose e aponte para o `/metrics` da app (integração OpenMetrics). Compare o que foi preciso configurar em cada lado.

## ✅ Pronto quando você conseguir
- explicar o caminho `/metrics → scrape → PromQL → painel`
- escrever uma query de taxa de erro sem colar
- criar um alerta novo e fazer ele disparar
