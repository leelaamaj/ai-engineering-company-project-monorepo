from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from accounts import Accounts
from database import SupplierDirectory, create_inventory_schema, database_path, inventory_engine
from routers.inventory import router as inventory_router
from routes.accounts import auth, profiles, users
from routes.incidents import router as incident_router
from routes.suppliers import router as supplier_router
from security import AuthSettings


BACKOFFICE = Path(__file__).resolve().parents[2] / "uis" / "backoffice"


class BackofficeFiles(StaticFiles):
    async def get_response(self, path, scope):
        if any(part.startswith(".") for part in Path(path).parts):
            raise HTTPException(404)
        return await super().get_response(path, scope)


def create_app(path: Path | None = None, *, auth_settings: AuthSettings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings = auth_settings or AuthSettings.load()
        supplier_path = path or database_path()
        if supplier_path.resolve() == settings.account_path.resolve():
            raise RuntimeError("Accounts and suppliers require separate TinyDB files.")
        app.state.auth_settings = settings
        app.state.accounts = Accounts(settings.account_path)
        engine = inventory_engine()
        app.state.inventory_engine = engine
        try:
            if engine is not None:
                create_inventory_schema(engine)
            with SupplierDirectory(supplier_path) as directory:
                directory.seed()
                app.state.supplier_directory = directory
                yield
        finally:
            if engine is not None:
                engine.dispose()
            app.state.accounts.db.close()

    app = FastAPI(
        title="TrackFlow Backoffice API",
        description="Analyze incident CSV files and manage procurement suppliers.",
        lifespan=lifespan,
    )
    app.include_router(auth)
    app.include_router(users)
    app.include_router(profiles)
    app.include_router(incident_router)
    app.include_router(supplier_router)
    app.include_router(inventory_router)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, error: RequestValidationError):
        # An invalid input can be non-finite and cannot be echoed as JSON.
        detail = [
            {field: item[field] for field in ("loc", "msg", "type")}
            for item in error.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": detail})

    @app.get("/", include_in_schema=False)
    def home():
        return RedirectResponse("/backoffice/")

    @app.get("/backoffice/inventory-config", include_in_schema=False)
    def inventory_config():
        settings = dotenv_values(BACKOFFICE / ".env.local")
        origin = settings.get("NEXT_PUBLIC_INVENTORY_API_URL") or ""
        parts = urlsplit(origin)
        if origin and (
            parts.scheme not in {"https", "http"} or not parts.hostname or parts.username is not None
            or parts.path not in {"", "/"} or parts.query or parts.fragment
            or (parts.scheme == "http" and parts.hostname not in {"localhost", "127.0.0.1", "::1"})
        ):
            raise HTTPException(500, "Invalid inventory API origin.")
        return JSONResponse({"base_url": origin}, headers={"Cache-Control": "no-store"})

    app.mount("/backoffice", BackofficeFiles(directory=BACKOFFICE, html=True), name="backoffice")
    return app


app = create_app()
