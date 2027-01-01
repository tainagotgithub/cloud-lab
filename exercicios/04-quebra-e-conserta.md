# Fase 4 — Quebra e conserta

**Objetivo:** treinar investigação. Uma pessoa quebra algo em segredo, a outra recebe só o **sintoma** (como num chamado de verdade) e investiga.

**Docs desta fase:** [docker compose ps](https://docs.docker.com/reference/cli/docker/compose/ps/) · [docker inspect](https://docs.docker.com/reference/cli/docker/inspect/) · [docker stats](https://docs.docker.com/reference/cli/docker/container/stats/)

**Regras do jogo**
- Quem investiga só recebe o sintoma — nunca a causa.
- Vale tudo para investigar: logs, métricas, `docker inspect`, `docker compose ps`, Grafana, ler o código.
- No final, um mini post-mortem por escrito: sintoma → causa → como descobriu → correção → como evitar.

**Kit de investigação, nessa ordem** (todos os `docker compose` são rodados de dentro de `local/`):
1. `docker compose ps`: quem está de pé, quem está *unhealthy*?
2. `docker compose logs --tail=50 <serviço>`: o que o serviço está reclamando?
3. Grafana / Prometheus: quando começou? Afeta todas as rotas ou só uma?
4. `docker inspect`, `docker compose exec <serviço> sh`: olhar dentro do container
5. `git diff` nas configs: o que mudou por último?

---

## Cenários (as respostas ficam dobradas — só quem conduz abre)

### 1. "A API está retornando 502"
<details><summary>Como quebrar / solução</summary>

Em `local/nginx/default.conf`, troque `app:8000` por `app:8001` e rode `docker compose restart nginx`.
Pista esperada: logs do nginx mostram `connect() failed (111: Connection refused)` — o proxy está batendo na porta errada.
</details>

### 2. "O /health está retornando 503"
<details><summary>Como quebrar / solução</summary>

`docker compose stop db`
Pista: a app responde, mas o `/health` consulta o banco. Serve para conversar sobre os dois health checks: derrubar a app por causa do banco ajudaria em quê?
</details>

### 3. "Depois do último deploy a app não sobe"
<details><summary>Como quebrar / solução</summary>

No `compose.yml`, troque o `DATABASE_URL` para uma senha errada (escreva à mão em vez de usar a variável) e rode `docker compose up -d`.
Pista: o container sobe mas fica `unhealthy`. O erro de senha aparece no log do **Postgres**, não da app — quem reclama nem sempre é quem errou.
</details>

### 4. "O dashboard parou de mostrar dados"
<details><summary>Como quebrar / solução</summary>

Em `prometheus.yml`, troque `port: 8000` por `port: 9000` no job da app e rode `docker compose restart prometheus`.
Pista: http://localhost:9090/targets mostra o target DOWN, mas a API funciona normalmente. Bom para discutir "a observabilidade também falha" — e quem monitora o monitor?
</details>

### 5. "Está tudo lento"
<details><summary>Como quebrar / solução</summary>

Limite a CPU da app: adicione `cpus: "0.10"` no serviço `app` do compose, rode `up -d` e gere carga com `hey`.
Pista: o painel de CPU do cAdvisor mostra a app travada no teto. A latência explode sem nenhum erro nos logs.
(`0.05` também funciona mas é extremo: o uvicorn leva ~2 min só para subir e o `/health` estoura o timeout,
virando `unhealthy` — vira um incidente duplo e pode atrapalhar a investigação.)
</details>

### 6. "Perdi todas as notas"
<details><summary>Como quebrar / solução</summary>

`docker compose down -v && docker compose up -d`
Pista: nenhum erro, só os dados sumiram. Serve para conversar sobre volumes, backup e rastreabilidade (o histórico do terminal entrega).
</details>

### 7. "O container reinicia sozinho o tempo todo"
<details><summary>Como quebrar / solução</summary>

Adicione `mem_limit: 20m` na app.
Pista: `docker inspect` mostra `OOMKilled: true` — o container estourou o limite de memória e o kernel o matou (exit code 137 = SIGKILL).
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
