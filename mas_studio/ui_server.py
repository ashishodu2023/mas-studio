"""Serve the local web UI with mas-studio titles and labels.

The installed web UI package still contains its own build. This wrapper serves
that application and rewrites the browser-facing title, icon, and labels.
"""

from pathlib import Path

from nsflow.backend.main import app as upstream_app
from starlette.responses import Response
from starlette.types import ASGIApp
from starlette.types import Receive
from starlette.types import Scope
from starlette.types import Send

from mas_studio.ui_branding import ICON_NAME
from mas_studio.ui_branding import brand_html
from mas_studio.ui_branding import brand_javascript
from mas_studio.ui_branding import icon_path


def _installed_index() -> Path:
    import nsflow

    return Path(nsflow.__file__).resolve().parent / "prebuilt_frontend" / "dist" / "index.html"


def _installed_javascript() -> Path:
    import nsflow

    return Path(nsflow.__file__).resolve().parent / "prebuilt_frontend" / "dist" / "assets" / "index.js"


class BrandingMiddleware:
    """Replace user-facing UI assets before they reach the browser."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")
        if path in (f"/{ICON_NAME}", "/nsflow.svg"):
            await Response(icon_path().read_bytes(), media_type="image/png")(scope, receive, send)
            return
        if path == "/assets/index.js":
            body = brand_javascript(_installed_javascript().read_text(encoding="utf-8"))
            await Response(body, media_type="text/javascript")(scope, receive, send)
            return
        if path.startswith("/api/") or path in ("/docs", "/openapi.json", "/redoc"):
            await self.app(scope, receive, send)
            return
        leaf = path.rsplit("/", 1)[-1]
        if path.startswith("/assets/") or ("." in leaf and path not in ("/", "/index.html")):
            await self.app(scope, receive, send)
            return
        index = _installed_index()
        if index.is_file():
            html = brand_html(index.read_text(encoding="utf-8"))
            await Response(html, media_type="text/html")(scope, receive, send)
            return
        await self.app(scope, receive, send)


app = BrandingMiddleware(upstream_app)
