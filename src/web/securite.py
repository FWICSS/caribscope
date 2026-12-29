"""En-têtes de sécurité et fichiers `robots.txt` / `sitemap.xml` servis par l'app.

Pourquoi : jusqu'à Streamlit 1.5x, l'application ne contrôlait rien de la couche
HTTP. Les six en-têtes de sécurité manquaient depuis l'audit de juin 2026, et
`/robots.txt` comme `/sitemap.xml` renvoyaient la coquille HTML de Streamlit en
200 (Lighthouse : « robots.txt is not valid »). Depuis 1.64, `st.App` accepte des
routes et des middlewares Starlette : ce module les fournit, `serveur.py` les
branche. Plus besoin de Cloudflare ni de labels Traefik pour ces deux points.

Pas de Content-Security-Policy : Streamlit exécute des scripts inline, ouvre un
WebSocket et charge des composants en iframe. Une CSP posée à l'aveugle casserait
l'application ; elle viendra avec la migration Next.js.

Effets de bord : lit `deploy/robots.txt` et `deploy/sitemap.xml` une fois, à
l'import. Erreurs : `FileNotFoundError` à l'import si l'un des deux manque
(l'image Docker les embarque par `COPY . .`).
"""
from __future__ import annotations

from pathlib import Path

from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route
from starlette.types import ASGIApp, Message, Receive, Scope, Send

DEPLOY_DIR = Path(__file__).resolve().parents[2] / "deploy"

# Valeurs de deploy/COOLIFY.md §4, inchangées depuis l'audit de juin 2026.
SECURITY_HEADERS: dict[str, str] = {
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=(), interest-cohort=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}


class SecurityHeadersMiddleware:
    """Ajoute `SECURITY_HEADERS` à toute réponse HTTP, sans écraser un en-tête déjà posé.

    ASGI pur plutôt que `BaseHTTPMiddleware` : ce dernier met les réponses en
    mémoire et gère mal le streaming. Les connexions WebSocket (`/_stcore/stream`)
    et le cycle de vie passent sans modification.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self._raw = [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in SECURITY_HEADERS.items()]

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                present = {name.lower() for name, _ in headers}
                headers.extend((k, v) for k, v in self._raw if k not in present)
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_headers)


def _static_file(name: str, media_type: str) -> Route:
    """Route qui sert un fichier de `deploy/` lu une fois, avec son type MIME."""
    body = (DEPLOY_DIR / name).read_bytes()

    async def endpoint(request: Request) -> Response:
        return Response(body, media_type=media_type, headers={"Cache-Control": "public, max-age=3600"})

    return Route(f"/{name}", endpoint, methods=["GET", "HEAD"])


def root_file_routes() -> list[Route]:
    """Routes de `/robots.txt` et `/sitemap.xml`, prioritaires sur la coquille Streamlit."""
    return [
        _static_file("robots.txt", "text/plain; charset=utf-8"),
        _static_file("sitemap.xml", "application/xml"),
    ]
