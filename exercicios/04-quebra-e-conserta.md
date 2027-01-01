# Fase 4 — Quebra e conserta

**Objetivo:** praticar investigação. Você quebra algo sem contar o quê, ela recebe só o **sintoma** (como num chamado real) e investiga.

**Regras do jogo**
- Ela só recebe o sintoma.
- Vale tudo: logs, métricas, `docker inspect`, `docker compose ps`, Grafana, ler o código.
- No final ela escreve um mini post-mortem: sintoma → causa → como descobriu → correção → como evitar.

**Ferramentas que ela deveria usar, nesta ordem**
1. `docker compose ps`: o que está de pé, o que está *unhealthy*?
2. `docker compose logs --tail=50 <serviço>`
3. Grafana / Prometheus: quando começou? Afeta todas as rotas?
4. `docker inspect`, `docker compose exec <serviço> sh`
5. Ler a config que mudou (`git diff` é o melhor amigo)

---

## Cenários (as respostas ficam nos blocos recolhidos, para quem conduz)

### 1. "A API está retornando 502"
<details><summary>Como quebrar / solução</summary>

Em `local/nginx/default.conf`, troque `app:8000` por `app:8001` e rode `docker compose restart nginx`.
Pista esperada: logs do nginx mostram `connect() failed (111: Connection refused)`.
</details>

### 2. "O /health está retornando 503"
<details><summary>Como quebrar / solução</summary>

`docker compose stop db`
Pista: a app responde, mas o `/health` checa o banco. Serve para discutir liveness vs. readiness: matar a app por causa do banco ajudaria?
</details>

### 3. "Depois do último deploy a app não sobe"
<details><summary>Como quebrar / solução</summary>

No `compose.yml`, troque o `DATABASE_URL` para uma senha errada (escreva à mão em vez de usar a variável) e rode `docker compose up -d`.
Pista: o container sobe mas fica `unhealthy`. O erro de autenticação aparece nos logs do **Postgres**, não da app.
</details>

### 4. "O dashboard parou de mostrar dados"
<details><summary>Como quebrar / solução</summary>

Em `prometheus.yml`, troque `port: 8000` por `port: 9000` no job da app e rode `docker compose restart prometheus`.
Pista: http://localhost:9090/targets mostra o alvo DOWN, mas a API funciona normalmente. Bom para discutir "o monitoramento também pode quebrar" e quem monitora o monitor.
</details>

### 5. "Está tudo lento"
<details><summary>Como quebrar / solução</summary>

Limite a CPU da app: adicione `cpus: "0.10"` no serviço `app` do compose, rode `up -d` e gere carga com `hey`.
Pista: o painel de CPU do cAdvisor mostra a app travada no teto. Latência sobe sem nenhum erro nos logs.
(`0.05` também funciona mas é extremo: o uvicorn leva ~2 min só para subir e o `/health` passa do timeout,
virando `unhealthy` — o que dá um incidente duplo e pode confundir a investigação.)
</details>

### 6. "Perdi todas as notas"
<details><summary>Como quebrar / solução</summary>

`docker compose down -v && docker compose up -d`
Pista: nenhum erro, só dados sumiram. Serve para discutir volumes, backup e "quem rodou o quê" (histórico do shell).
</details>

### 7. "O container reinicia sozinho o tempo todo"
<details><summary>Como quebrar / solução</summary>

Adicione `mem_limit: 20m` na app.
Pista: `docker inspect` mostra `OOMKilled: true`, e `docker compose ps` mostra restarts.
</details>

---

## Modelo de post-mortem

```markdown
## Incidente: <título>
- **Sintoma:**
- **Impacto:** (quais rotas, por quanto tempo)
- **Linha do tempo:**
- **Causa raiz:**
- **Como foi detectado / investigado:**
- **Correção:**
- **Como evitar:** (alerta novo? validação? teste?)
```
