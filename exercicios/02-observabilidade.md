# Fase 2 — Observabilidade

**Objetivo:** aprender a *enxergar* o que a app está fazendo — métricas, dashboards e alertas — sem nenhuma ferramenta paga.

**Docs desta fase:** [Prometheus — queries](https://prometheus.io/docs/prometheus/latest/querying/basics/) · [PromQL — exemplos](https://prometheus.io/docs/prometheus/latest/querying/examples/) · [funções PromQL](https://prometheus.io/docs/prometheus/latest/querying/functions/) · [regras de alerta](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) · [Grafana — dashboards](https://grafana.com/docs/grafana/latest/dashboards/) · [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/)

**Antes de começar:** a stack do compose precisa estar no ar (`cd local && docker compose up -d --build`). Confira com `docker compose ps` — devem aparecer 7 serviços `Up`.

Três endereços para decorar:

| Ferramenta | URL | O que ela é |
|---|---|---|
| Prometheus | http://localhost:9090 | coleta e armazena as métricas |
| Grafana | http://localhost:3000 | os dashboards — login `admin` + a senha `GRAFANA_ADMIN_PASSWORD` do seu `local/.env` |
| Alertmanager | http://localhost:9093 | para onde os alertas vão quando disparam |

> Perdeu a senha? Está no arquivo `local/.env` — é a `GRAFANA_ADMIN_PASSWORD` que você criou na fase 1.

---

## 2.1 Como a métrica chega até o gráfico

Antes de clicar, entenda o caminho — é sempre o mesmo, em qualquer empresa:

```
a app expõe seus números em /metrics  →  o Prometheus coleta a cada 15s (scrape)  →  o Grafana consulta (PromQL)  →  gráfico
```

**Veja a matéria-prima.** A app publica as métricas como texto puro em `/metrics`. Olhe:

```bash
docker compose exec app python -c "import urllib.request;print(urllib.request.urlopen('http://localhost:8000/metrics').read().decode()[:1500])"
# ↑ roda um Python de uma linha DENTRO do container app: chama /metrics
#   e imprime os primeiros 1500 caracteres da resposta
```

Você vai ver linhas como:

```
http_requests_total{method="GET",path="/notes",status="200"} 42.0
```

Lendo as partes: nome da métrica → *labels* (as dimensões da série: método, rota, status) → o valor atual. Um **counter** assim só cresce — é um acumulado, nunca diminui.

**Veja a coleta.** Abra http://localhost:9090/targets. Devem aparecer `cloud-lab-app` (um por réplica), `cadvisor` e `prometheus`, todos `UP`. É aqui que o Prometheus mostra quem ele monitora e quando foi o último scrape.

**Veja a consulta.** O Grafana não armazena nada — cada gráfico é uma *query* PromQL executada no Prometheus na hora.

**Pergunta:** o Prometheus *busca* as métricas (pull). O Datadog Agent, por exemplo, *envia* as métricas para a nuvem (push). Qual a vantagem de cada modelo? (Dica: se a app some, quem percebe primeiro — quem coleta ativamente ou quem espera receber?)

---

## 2.2 PromQL na prática

PromQL é a linguagem de consulta do Prometheus. Vamos testar na mão:

1. **Gere tráfego** para ter o que medir. Deixe rodando em outra divisão do Ghostty:
   ```bash
   hey -z 2m -c 5 http://localhost:8080/notes
   ```
   (ou fique clicando nos botões do painel http://localhost:8080/ui)

2. Abra http://localhost:9090 e clique na aba **Graph** (ou **Query**).

3. Cole cada query na caixa, aperte **Enter/Execute** e olhe — primeiro em modo *Table* (o valor agora), depois em *Graph* (a linha no tempo):

```promql
http_requests_total
```
→ várias séries, uma para cada combinação de método/rota/status. Os valores **só crescem** (é o acumulado).

```promql
rate(http_requests_total[1m])
```
→ agora virou "requisições **por segundo**". O `rate()` pega o contador que só sobe e devolve "quanto subiu por segundo no último minuto".

```promql
sum by (path) (rate(http_requests_total[1m]))
```
→ soma tudo agrupando por rota. `sum by (X)` = "agrupa por X e soma cada grupo".

```promql
sum(rate(http_requests_total{status=~"5.."}[1m])) / sum(rate(http_requests_total[1m]))
```
→ a **taxa de erro**: requisições com status 5xx divididas pelo total. `{status=~"5.."}` quer dizer "qualquer status começando com 5".

```promql
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))
```
→ o **p95 de latência**: "95% das requisições foram mais rápidas que esse valor".

**Perguntas:**
- Por que `http_requests_total` só sobe? O que o `rate()` faz com ele?
- O que é um *histogram*? Por que não dá para descobrir o p95 olhando a média? (Dica: 99 requisições de 10ms + 1 de 10s — qual a média? E 95% das requisições demoraram quanto?)

---

## 2.3 O dashboard RED no Grafana

1. Abra http://localhost:3000 → login `admin` + senha do `.env`.
2. No menu lateral, vá em **Dashboards**.
3. Clique na pasta **cloud-lab** → abra **cloud-lab — RED**.

Você verá três grupos de gráficos — é o padrão **RED**, o trio básico para monitorar qualquer serviço:

| Letra | Mede | Responde |
|---|---|---|
| **R**ate | requisições por segundo | "está tendo tráfego?" |
| **E**rrors | erros por segundo | "está falhando?" |
| **D**uration | latência | "está lento?" |

**Teste ao vivo:** deixe o dashboard aberto de um lado e o http://localhost:8080/ui do outro. Dispare `/error 50%` umas 10 vezes e veja o painel **Errors** subir (os gráficos atualizam a cada ~15s). Depois dispare `/slow 1.5s` e veja o painel **Duration**. É o tráfego virando métrica virando gráfico, ao vivo.

**Exercício:** criar um painel novo **do zero**, com "req/s só do `/notes`, separado por status":

1. **Dashboards → New → New dashboard → Add visualization**
2. Datasource: **Prometheus**
3. Na caixa de query, cole: `sum by (status) (rate(http_requests_total{path="/notes"}[1m]))`
4. **Apply** e depois **Save dashboard**

Depois exporte o JSON (engrenagem → *JSON model*) e compare com `local/observability/grafana/dashboards/cloud-lab.json` — aquele arquivo é o dashboard **definido em código**, é assim que ele já veio pronto (provisioning).

---

## 2.4 Alertas

Alerta = uma query PromQL avaliada em loop que **dispara** quando a condição fica verdadeira por tempo suficiente. As regras do lab moram em `local/observability/prometheus/alerts.yml` — abra e olhe o formato de uma:

```yaml
- alert: HighErrorRate            # nome do alerta
  expr: <fração de erro> > 0.05   # a condição de disparo (PromQL!)
  for: 1m                         # precisa ficar verdadeira por 1 minuto
  labels: severity: warning       # a severidade
  annotations: summary: "..."     # a mensagem enviada
```

**Veja os estados mudando** em http://localhost:9090/alerts enquanto provoca cada um:

| Alerta | Como provocar | O que você vai ver |
|---|---|---|
| `HighErrorRate` | `hey -z 3m -c 5 "http://localhost:8080/error?rate=0.3"` | `inactive` → `pending` → `firing` |
| `HighLatencyP95` | `hey -z 4m -c 5 "http://localhost:8080/slow?seconds=1.5"` | idem |
| `AppDown` | `docker compose stop app` | a app some do service discovery e o `absent()` dispara |

Quando chegar em `firing`, abra http://localhost:9093 — o Alertmanager é o destino dos alertas. Desfaça a provocação (`docker compose up -d app`, parar o `hey` com Ctrl+C) e veja o alerta voltar para `inactive` sozinho.

**Perguntas:**
- Para que serve o `for: 1m`? O que aconteceria sem ele? (Dica: alerta que dispara com qualquer ruído vira alerta ignorado — fadiga de alerta é um problema real)
- `AppDown` usa `absent(up{job="cloud-lab-app"} == 1)` — por que `up == 0` não basta? (Teste: com a app parada, rode `up{job="cloud-lab-app"}` no Prometheus. Aparece alguma série?)
- E se a app estiver de pé mas o **banco** cair? (Teste: `docker compose stop db`, olhe `/health` e os alertas.) Nenhum alerta dispara — escreva um para esse caso!

---

## 2.5 Extra: alerta de verdade

Crie um webhook no Discord/Slack/Telegram e configure como receiver no `local/observability/alertmanager/alertmanager.yml`.
A URL do webhook é um segredo: não commite. Pesquise `url_file` no Alertmanager.

## 2.6 Extra: comparar com Datadog

Se quiser ver a mesma coisa numa ferramenta paga: crie um trial do Datadog, suba o agent como mais um serviço no compose e aponte para o `/metrics` da app. Compare o que foi preciso configurar em cada lado.

## ✅ Pronto quando você conseguir
- explicar o caminho `/metrics → scrape → PromQL → dashboard`
- escrever uma query de taxa de erro sem colar
- criar um alerta novo e fazê-lo disparar
