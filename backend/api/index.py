"""Vercel entrypoint for the ValidAI backend.

Deployment layout (backend/ is the Vercel project root directory):
    backend/
      api/index.py        <- this file: re-exports the FastAPI app
      app/main.py         <- the FastAPI application (``app``)
      app/routers/ ...    <- API routers
      app/services/ ...   <- AI / risk / RAG services
      app/data/knowledge_base.json
      requirements.txt    <- dependencies Vercel installs (project root)
      vercel.json         <- function config (maxDuration, excludeFiles)
      .python-version     <- pins the Python runtime (3.12)

How Vercel serves it (verified against Vercel docs, 2026-12-10):
  * Vercel detects the FastAPI framework preset from ``fastapi`` in
    requirements.txt and loads the ASGI ``app`` from a supported entrypoint
    (``app/main.py`` is one: the same filenames inside ``app/`` count).
    The framework preset takes precedence over file-based functions, so
    the app handles ALL requests and this file does not become a second
    function — it is a thin, explicit re-export of the same ``app`` so the
    deployment has a single obvious ``api/index.py`` entrypoint and the
    import works identically locally (``from api.index import app``).
  * No adapter is needed: Vercel runs ASGI apps natively, so Mangum (an
    AWS Lambda adapter) is intentionally NOT used and NOT a dependency.
    See https://vercel.com/docs/frameworks/backend/fastapi and
    https://vercel.com/docs/functions/runtimes/python

Local check: from the backend/ directory,
    python -c "from api.index import app; print(app.title)"
"""
from app.main import app

__all__ = ["app"]
