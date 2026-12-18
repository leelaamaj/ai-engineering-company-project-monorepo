from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

import logging

from accounts import Accounts
from incident_manager import IncidentStore, incident_path
from routes.incident_manager import router as manager_router
from database import SupplierDirectory, database_path
from routes.accounts import auth, profiles, users
from routes.incidents import router as incident_router
from routes.suppliers import router as supplier_router
from security import AuthSettings


BACKOFFICE = Path(__file__).resolve().parents[2] / "uis" / "backoffice"


def create_app(path: Path | None = None, *, auth_settings: AuthSettings | None = None, incident_db_path: Path | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings = auth_settings or AuthSettings.load()
        supplier_path = path or database_path()
        if supplier_path.resolve() == settings.account_path.resolve():
            raise RuntimeError("Accounts and suppliers require separate TinyDB files.")
        app.state.auth_settings = settings
        app.state.accounts = Accounts(settings.account_path)
        manager_path = incident_db_path or (supplier_path.with_name("incidents.json") if path else incident_path())
        if manager_path.resolve() in {supplier_path.resolve(), settings.account_path.resolve()}:
            raise RuntimeError("Incidents require a separate TinyDB file.")
        with SupplierDirectory(supplier_path) as directory, IncidentStore(manager_path) as store:
            app.state.incident_store = store
            directory.seed()
            app.state.supplier_directory = directory
            yield

    app = FastAPI(
        title="TrackFlow Backoffice API",
        description="Analyze incident CSV files and manage procurement suppliers.",
        lifespan=lifespan,
    )
    app.include_router(auth)
    app.include_router(users)
    app.include_router(profiles)
    app.include_router(incident_router)
    app.include_router(manager_router)
    app.include_router(supplier_router)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError):
        if request.url.path.startswith('/api/incidents') and request.url.path not in {
            '/api/incidents/analyze', '/api/incidents/results/export',
        }:
            fields = []
            for item in error.errors():
                field = str(item['loc'][-1]) if item['loc'] else 'body'
                message = {'missing': 'This field is required.', 'string_too_long': 'Enter at most 120 characters.'}.get(item['type'], 'Enter a valid value.')
                fields.append({'field': field, 'message': message})
            return JSONResponse(status_code=400, content={**fields[0], 'errors': fields})
        # An invalid input can be non-finite and cannot be echoed as JSON.
        detail = [
            {field: item[field] for field in ("loc", "msg", "type")}
            for item in error.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": detail})

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, error: Exception):
        logging.getLogger(__name__).error("Unhandled API error: %s", type(error).__name__)
        return JSONResponse(status_code=500, content={"message": "Something went wrong. Please try again."})

    @app.get("/", include_in_schema=False)
    def home():
        return RedirectResponse("/backoffice/")

    app.mount("/backoffice", StaticFiles(directory=BACKOFFICE, html=True), name="backoffice")
    return app


app = create_app()
