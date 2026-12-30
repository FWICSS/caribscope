"""En-têtes de sécurité et fichiers racine servis par l'app (src/web/securite.py).

Les appels ASGI sont rejoués à la main : pas de dépendance de test en plus
(httpx), et l'on vérifie exactement ce que reçoit le serveur uvicorn.
"""
import asyncio
from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.responses import PlainTextResponse
from starlette.routing import Route

from src.web.securite import SECURITY_HEADERS, SecurityHeadersMiddleware, root_file_routes

ROOT = Path(__file__).resolve().parents[1]


def _shell(request):
    # Imite la coquille Streamlit, qui répond 200 en HTML sur toute route inconnue.
    return PlainTextResponse("<html>Streamlit</html>", media_type="text/html")


def _app(extra_headers=None):
    async def page(request):
        return PlainTextResponse("ok", headers=extra_headers or {})

    return Starlette(
        routes=[*root_file_routes(), Route("/page", page), Route("/{path:path}", _shell)],
        middleware=[Middleware(SecurityHeadersMiddleware)],
    )


def _get(app, path, method="GET"):
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method,
        "scheme": "http", "path": path, "raw_path": path.encode(), "query_string": b"",
        "headers": [], "client": ("127.0.0.1", 1), "server": ("127.0.0.1", 8501), "root_path": "",
    }
    asyncio.run(app(scope, receive, send))
    start = next(m for m in sent if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    headers = {k.decode().lower(): v.decode() for k, v in start["headers"]}
    return start["status"], headers, body


def test_toute_reponse_porte_les_six_en_tetes():
    status, headers, _ = _get(_app(), "/page")
    assert status == 200
    for name, value in SECURITY_HEADERS.items():
        assert headers[name.lower()] == value


def test_un_en_tete_deja_pose_n_est_pas_ecrase_ni_double():
    status, headers, _ = _get(_app({"X-Frame-Options": "DENY"}), "/page")
    assert headers["x-frame-options"] == "DENY"


def test_robots_txt_est_le_fichier_de_deploy_en_texte():
    status, headers, body = _get(_app(), "/robots.txt")
    assert status == 200
    assert headers["content-type"].startswith("text/plain")
    assert body == (ROOT / "deploy" / "robots.txt").read_bytes()
    assert b"Sitemap: https://caribscope.tafrap.fr/sitemap.xml" in body
    assert "strict-transport-security" in headers


def test_sitemap_xml_est_le_fichier_de_deploy_en_xml():
    status, headers, body = _get(_app(), "/sitemap.xml")
    assert status == 200
    assert headers["content-type"].startswith("application/xml")
    assert body == (ROOT / "deploy" / "sitemap.xml").read_bytes()


def test_head_sur_robots_repond_aussi():
    status, _, _ = _get(_app(), "/robots.txt", method="HEAD")
    assert status == 200


def test_les_autres_routes_restent_a_streamlit():
    status, headers, body = _get(_app(), "/Ouragan_du_Jour")
    assert body == b"<html>Streamlit</html>"
    assert headers["x-content-type-options"] == "nosniff"


def test_websocket_traverse_le_middleware_sans_modification():
    seen = []

    async def inner(scope, receive, send):
        seen.append(scope["type"])

    mw = SecurityHeadersMiddleware(inner)
    asyncio.run(mw({"type": "websocket"}, None, None))
    assert seen == ["websocket"]


def test_le_point_d_entree_est_detecte_par_streamlit_run():
    from streamlit.web.server.app_discovery import discover_asgi_app

    result = discover_asgi_app(ROOT / "serveur.py")
    assert result.is_asgi_app and result.app_name == "app"
    assert "streamlit run serveur.py" in (ROOT / "start.sh").read_text(encoding="utf-8")


def _get_host(app, path, host, query=b""):
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET",
        "scheme": "http", "path": path, "raw_path": path.encode(), "query_string": query,
        "headers": [(b"host", host.encode())], "client": ("127.0.0.1", 1),
        "server": ("127.0.0.1", 8501), "root_path": "",
    }
    asyncio.run(app(scope, receive, send))
    start = next(m for m in sent if m["type"] == "http.response.start")
    headers = {k.decode().lower(): v.decode() for k, v in start["headers"]}
    return start["status"], headers


def _app_redirige():
    from src.web.securite import AncienDomaineMiddleware

    async def page(request):
        return PlainTextResponse("ok")

    return Starlette(
        routes=[Route("/{path:path}", page)],
        middleware=[Middleware(AncienDomaineMiddleware), Middleware(SecurityHeadersMiddleware)],
    )


def test_ancien_domaine_redirige_en_301_avec_chemin_et_requete():
    status, headers = _get_host(_app_redirige(), "/Ouragan_du_Jour", "caribscope.fwicss.fr", b"annee=2017")
    assert status == 301
    assert headers["location"] == "https://caribscope.tafrap.fr/Ouragan_du_Jour?annee=2017"


def test_ancien_domaine_en_www_et_avec_port_redirige_aussi():
    status, headers = _get_host(_app_redirige(), "/", "www.caribscope.fwicss.fr:443")
    assert status == 301
    assert headers["location"] == "https://caribscope.tafrap.fr/"


def test_nouveau_domaine_et_acces_local_ne_sont_pas_rediriges():
    for host in ("caribscope.tafrap.fr", "localhost:8501", "127.0.0.1"):
        status, _ = _get_host(_app_redirige(), "/", host)
        assert status == 200, host


def test_websocket_de_l_ancien_domaine_traverse_sans_redirection():
    from src.web.securite import AncienDomaineMiddleware

    seen = []

    async def inner(scope, receive, send):
        seen.append(scope["type"])

    asyncio.run(AncienDomaineMiddleware(inner)({"type": "websocket", "headers": [(b"host", b"caribscope.fwicss.fr")]}, None, None))
    assert seen == ["websocket"]
