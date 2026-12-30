"""Point d'entrée ASGI de CaribScope (lancé par `start.sh` via `streamlit run`).

`streamlit run` repère `app = st.App(...)` par analyse du code : l'appel doit
rester écrit ici, littéralement. L'application elle-même reste `app.py` et
`pages/` ; ce fichier n'ajoute que la couche HTTP (src/web/securite.py).
"""
from starlette.middleware import Middleware

import streamlit as st
from src.web.securite import AncienDomaineMiddleware, SecurityHeadersMiddleware, root_file_routes

app = st.App(
    "app.py",
    routes=root_file_routes(),
    middleware=[Middleware(AncienDomaineMiddleware), Middleware(SecurityHeadersMiddleware)],
)
