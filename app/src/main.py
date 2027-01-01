"""API do cloud-lab.

Uma API pequena de propósito: dá para entender inteira em 10 minutos e mesmo
assim ela tem tudo o que um serviço "de verdade" precisa para ser operado:
healthcheck, métricas, dependência de banco e formas de simular problemas.
"""

import logging
import os
import random
import socket
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel

from .storage import build_storage

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='{"ts":"%(asctime)s","level":"%(levelname)s","msg":"%(message)s"}',
)
log = logging.getLogger("cloud-lab")

APP_VERSION = os.getenv("APP_VERSION", "dev")
HOSTNAME = socket.gethostname()

app = FastAPI(title="cloud-lab", version=APP_VERSION)
storage = build_storage(os.getenv("DATABASE_URL"))

REQUESTS = Counter(
    "http_requests_total",
    "Total de requisições HTTP",
    ["method", "path", "status"],
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Latência das requisições HTTP",
    ["method", "path"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5),
)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        # Usa a rota "modelo" (ex.: /notes/{id}) para não explodir a cardinalidade.
        # Rotas inexistentes (404) viram "unmatched" pelo mesmo motivo.
        route = request.scope.get("route")
        path = getattr(route, "path", "unmatched")
        if path != "/metrics":
            elapsed = time.perf_counter() - start
            REQUESTS.labels(request.method, path, str(status)).inc()
            LATENCY.labels(request.method, path).observe(elapsed)
            log.info("%s %s %s %.3fs", request.method, request.url.path, status, elapsed)


class NoteIn(BaseModel):
    text: str


@app.get("/")
def root():
    return {"app": "cloud-lab", "version": APP_VERSION, "host": HOSTNAME, "storage": storage.kind}


@app.get("/ui", response_class=HTMLResponse)
def ui():
    """Painel visual do lab: mesma API, mas dá para *ver* o que acontece."""
    return Path(__file__).with_name("ui.html").read_text(encoding="utf-8")


@app.get("/health")
def health():
    """Liveness + readiness simplificados: se o banco estiver fora, retorna 503."""
    if not storage.ping():
        raise HTTPException(status_code=503, detail="storage indisponível")
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/notes")
def list_notes():
    return storage.list_notes()


@app.post("/notes", status_code=201)
def create_note(note: NoteIn):
    return storage.add_note(note.text)


@app.get("/slow")
def slow(seconds: float | None = None):
    """Simula latência. Sem parâmetro, dorme entre 0.5s e 2s."""
    delay = seconds if seconds is not None else random.uniform(0.5, 2.0)
    delay = max(0.0, min(delay, 10.0))
    time.sleep(delay)
    return {"slept": round(delay, 3)}


@app.get("/error")
def error(rate: float = 1.0):
    """Simula falhas. rate=0.3 → 30% das chamadas retornam 500."""
    if random.random() < rate:
        log.error("erro simulado em /error")
        raise HTTPException(status_code=500, detail="erro simulado")
    return {"status": "sobreviveu"}
