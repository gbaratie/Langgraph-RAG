"""
Protection de l'API : clé d'administration, limite de débit et taille d'upload.

- Les routes qui modifient le corpus ou les réglages exigent l'en-tête X-Admin-Key,
  comparé à la variable ADMIN_API_KEY (côté serveur uniquement, jamais NEXT_PUBLIC_).
  Sans ADMIN_API_KEY, l'administration est ouverte en local et fermée sur Render.
- /query est limité par IP (QUERY_RATE_LIMIT requêtes par QUERY_RATE_WINDOW secondes)
  et globalement par jour (QUERY_DAILY_LIMIT), pour plafonner le coût OpenAI.
- Les fichiers importés sont lus par morceaux et refusés au-delà de MAX_UPLOAD_MB.
"""
from __future__ import annotations

import hmac
import os
import threading
import time
from collections import deque

from fastapi import HTTPException, Request, UploadFile


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def require_admin(request: Request) -> None:
    """Dépendance FastAPI : refuse la requête sans clé d'administration valide."""
    expected = os.getenv("ADMIN_API_KEY", "").strip()
    if not expected:
        if os.getenv("RENDER"):
            raise HTTPException(503, "Administration désactivée : ADMIN_API_KEY non configurée")
        return  # développement local
    provided = request.headers.get("X-Admin-Key", "").strip()
    if not provided or not hmac.compare_digest(provided.encode(), expected.encode()):
        raise HTTPException(401, "Clé d'administration invalide ou manquante")


def client_ip(request: Request) -> str:
    """IP du client ; derrière Render, la première adresse de X-Forwarded-For."""
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "inconnu"


class RateLimiter:
    """Fenêtre glissante en mémoire : par IP, plus un plafond global par jour."""

    def __init__(self, per_ip: int, window_s: int, daily: int):
        self.per_ip, self.window_s, self.daily = per_ip, window_s, daily
        self._hits: dict[str, deque[float]] = {}
        self._day: deque[float] = deque()
        self._lock = threading.Lock()

    def check(self, key: str, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        with self._lock:
            while self._day and now - self._day[0] > 86400:
                self._day.popleft()
            if len(self._day) >= self.daily:
                raise HTTPException(429, "Limite quotidienne de questions atteinte, réessayez demain")
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] > self.window_s:
                hits.popleft()
            if len(hits) >= self.per_ip:
                raise HTTPException(429, "Trop de questions, réessayez dans quelques minutes")
            hits.append(now)
            self._day.append(now)
            if len(self._hits) > 10000:  # évite une croissance sans fin
                self._hits = {k: v for k, v in self._hits.items() if v and now - v[-1] <= self.window_s}


query_limiter = RateLimiter(
    per_ip=_int_env("QUERY_RATE_LIMIT", 20),
    window_s=_int_env("QUERY_RATE_WINDOW", 600),
    daily=_int_env("QUERY_DAILY_LIMIT", 500),
)


def limit_queries(request: Request) -> None:
    """Dépendance FastAPI pour /query."""
    query_limiter.check(client_ip(request))


async def read_upload_limited(file: UploadFile) -> bytes:
    """Lit un fichier importé par morceaux ; 413 au-delà de MAX_UPLOAD_MB (défaut 20)."""
    max_bytes = _int_env("MAX_UPLOAD_MB", 20) * 1024 * 1024
    chunks, total = [], 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(413, f"Fichier trop volumineux (maximum {max_bytes // (1024 * 1024)} Mo)")
        chunks.append(chunk)
    return b"".join(chunks)
