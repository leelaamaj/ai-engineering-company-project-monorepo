from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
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

    app.mount("/backoffice", StaticFiles(directory=BACKOFFICE, html=True), name="backoffice")
    return app


app = create_app()
