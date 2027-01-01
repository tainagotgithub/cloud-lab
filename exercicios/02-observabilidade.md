# Fase 2 — Observabilidade

**Objetivo:** entender métricas, consultas, dashboards e alertas montando tudo na mão, sem ferramenta paga.

**Antes de começar:** a stack do compose precisa estar no ar (`cd local && docker compose up -d --build`). Confira com `docker compose ps` — deve ter 7 serviços `Up`.

Três portas para memorizar:

| Ferramenta | URL | O que é |
|---|---|---|
| Prometheus | http://localhost:9090 | o banco de dados de métricas (ele *coleta e guarda*) |
| Grafana | http://localhost:3000 | os gráficos (ele *mostra* — login `admin` + a senha `GRAFANA_ADMIN_PASSWORD` do seu `local/.env`) |
| Alertmanager | http://localhost:9093 | para onde os alertas vão quando disparam |

> Perdeu a senha? Está no arquivo `local/.env` — é a `GRAFANA_ADMIN_PASSWORD` que você criou na fase 1.

---

## 2.1 Como a métrica chega até o gráfico

Antes de clicar em qualquer coisa, entenda o caminho — ele é sempre o mesmo, em qualquer empresa:

```
app expõe /metrics  →  Prometheus puxa (scrape) a cada 15s  →  Grafana pergunta (PromQL)  →  painel
```

**Veja a matéria-prima.** A app publica as métricas dela como texto puro em `/metrics`. Olhe:

```bash
docker compose exec app python -c "import urllib.request;print(urllib.request.urlopen('http://localhost:8000/metrics').read().decode()[:1500])"
```

Você vai ver linhas como:

```
http_requests_total{method="GET",path="/notes",status="200"} 42.0
```

Lendo as partes: nome da métrica → *labels* (o "endereço" da série: método, rota, status) → valor atual. Um **counter** assim só sobe — é um contador de eventos desde que a app ligou.

**Veja o coletor.** Abra http://localhost:9090/targets. Devem aparecer `cloud-lab-app` (um por réplica), `cadvisor` e `prometheus`, todos com estado `UP`. É aqui que o Prometheus confessa quem ele vigia e quando foi o último scrape.

**Veja o consumidor.** O Grafana não guarda nada — cada gráfico é uma *pergunta* (PromQL) feita ao Prometheus na hora.

**Pergunta:** o Prometheus *puxa* as métricas (pull). O Datadog Agent, por exemplo, coleta localmente e *empurra* para a nuvem (push). Qual é a vantagem de cada modelo? (Dica: pense em quem sabe que a app **devia** existir quando ela some.)

---

## 2.2 PromQL na prática

PromQL é a linguagem de consulta do Prometheus — pense "SQL para métricas". Vamos testar na mão:

1. **Gere tráfego** para ter o que medir. Deixe rodando em outro painel do Ghostty:
   ```bash
   hey -z 2m -c 5 http://localhost:8080/notes
   ```
   (ou fique clicando nos botões do painel http://localhost:8080/ui)

2. Abra http://localhost:9090 e clique na aba **Graph** (ou **Query**).

3. Cole cada query na caixa, aperte **Enter/Execute** e olhe o resultado — primeiro em modo *Table* (o número agora), depois em *Graph* (a linha no tempo):

```promql
http_requests_total
```
→ um monte de séries, uma para cada combinação de method/path/status. Os valores **só crescem**.

```promql
rate(http_requests_total[1m])
```
→ agora aparece em requisições **por segundo**. O `rate()` pega o contador que só sobe e devolve "quanto cresceu por segundo na janela de 1 minuto".

```promql
sum by (path) (rate(http_requests_total[1m]))
```
→ soma todas as séries agrupando por rota. `sum by (X)` é o `GROUP BY` do PromQL.

```promql
sum(rate(http_requests_total{status=~"5.."}[1m])) / sum(rate(http_requests_total[1m]))
```
→ a **taxa de erro**: requisições com status 5xx divididas pelo total. `{status=~"5.."}` é regex — "qualquer status que comece com 5".

```promql
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))
```
→ o **p95 de latência**: "95% das requisições foram mais rápidas que esse valor".

**Perguntas:**
- Por que `http_requests_total` só sobe? O que o `rate()` faz com ele?
- O que é um *histogram*? Por que não dá para calcular p95 a partir de uma média? (Dica: 99 reqs de 10ms + 1 req de 10s — qual a média? qual o p95?)

---

## 2.3 O dashboard RED no Grafana

1. Abra http://localhost:3000 → login `admin` + senha do `.env`.
2. No menu lateral, vá em **Dashboards**.
3. Clique na pasta **cloud-lab** → abra **cloud-lab — RED**.

Você verá três linhas de gráficos — é o padrão **RED**, o básico para qualquer serviço:

| Letra | Significa | Responde |
|---|---|---|
| **R**ate | requisições por segundo | "está tendo tráfego?" |
| **E**rrors | erros por segundo | "está quebrando?" |
| **D**uration | latência | "está lento?" |

**Teste ao vivo:** deixe o dashboard aberto de um lado e o http://localhost:8080/ui do outro. Clique em `/error 50%` umas 10 vezes e veja o painel **Errors** subir (os gráficos atualizam a cada ~15s). Depois clique em `/slow 1.5s` e veja o painel **Duration**. É o trio causa → métrica → gráfico acontecendo na sua frente.

**Exercício:** criar um painel novo **do zero**, com "req/s só do `/notes`, separado por status":

1. **Dashboards → New → New dashboard → Add visualization**
2. Datasource: **Prometheus**
3. Na caixa de query, cole: `sum by (status) (rate(http_requests_total{path="/notes"}[1m]))`
4. **Apply** e depois **Save dashboard**

Depois exporte o JSON (engrenagem → *JSON model*) e compare com o arquivo `local/observability/grafana/dashboards/cloud-lab.json` — aquele arquivo é o dashboard **em código**, é assim que ele já veio pronto (provisioning).

---

## 2.4 Alertas

Alerta = uma query PromQL que fica rodando sozinha e "grita" quando a condição é verdadeira por tempo suficiente. As regras do lab estão em `local/observability/prometheus/alerts.yml` — abra o arquivo e olhe a estrutura de uma:

```yaml
- alert: HighErrorRate            # nome
  expr: <taxa de erro> > 0.05     # a condição (PromQL!)
  for: 1m                         # tem que ser verdade por 1 minuto
  labels: severity: warning       # etiqueta para rotear/classificar
  annotations: summary: "..."     # texto que sai na notificação
```

**Acompanhe os estados** em http://localhost:9090/alerts enquanto provoca cada um:

| Alerta | Como provocar | O que acontece |
|---|---|---|
| `HighErrorRate` | `hey -z 3m -c 5 "http://localhost:8080/error?rate=0.3"` | sobe para `pending` → `firing` |
| `HighLatencyP95` | `hey -z 4m -c 5 "http://localhost:8080/slow?seconds=1.5"` | idem |
| `AppDown` | `docker compose stop app` | a app some do scrape, `absent()` dispara |

Quando chegar a `firing`, olhe http://localhost:9093 — o Alertmanager é a "caixa de entrada" dos alertas. Desfaça a provocação (`docker compose up -d app`, parar o `hey` com Ctrl+C) e veja o alerta voltar para `inactive` sozinho.

**Perguntas:**
- Para que serve o `for: 1m`? O que aconteceria sem ele?
- `AppDown` usa `absent(up{job="cloud-lab-app"} == 1)` — por que `up == 0` não basta? (Teste: com a app parada, rode `up{job="cloud-lab-app"}` no Prometheus. Aparece alguma série?)
- E se a app estiver rodando mas o **banco** cair? (Teste: `docker compose stop db`, olhe `/health` e os alertas.) Nenhum alerta dispara — escreva um para esse caso!

---

## 2.5 Extra: notificação de verdade

Crie um webhook no Discord/Slack/Telegram e configure como receiver no `local/observability/alertmanager/alertmanager.yml`.
A URL do webhook é um segredo: não commite. Pesquise `url_file` no Alertmanager.

## 2.6 Extra: comparar com Datadog

Se quiser ver a mesma coisa numa ferramenta comercial: crie um trial do Datadog, suba o agent como mais um serviço no compose e aponte para o `/metrics` da app (integração OpenMetrics). Compare o que foi preciso configurar em cada lado.

## ✅ Pronto quando você conseguir
- explicar o caminho `/metrics → scrape → PromQL → painel`
- escrever uma query de taxa de erro sem colar
- criar um alerta novo e fazer ele disparar
