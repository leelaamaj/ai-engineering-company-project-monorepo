import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from accounts import Accounts
from database import SupplierDirectory, database_path
from routes.accounts import auth, profiles, users
from routes.incidents import router as incident_router
from routes.suppliers import router as supplier_router
from security import AuthSettings


logger = logging.getLogger(__name__)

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
        with SupplierDirectory(supplier_path) as directory:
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
    app.include_router(supplier_router)

    @app.middleware("http")
    async def safe_server_errors(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as error:
            logger.error("Unhandled Backoffice request failure (%s)", type(error).__name__)
            return JSONResponse(status_code=500, content={"detail": "The service could not complete the request."})

    @app.exception_handler(StarletteHTTPException)
    async def safe_http_error(_: Request, error: StarletteHTTPException):
        messages = {
            400: "The request could not be read. Check the submitted data.",
            404: "The requested resource could not be found.",
            405: "This action is not available for the requested resource.",
        }
        # Application HTTP errors use authored messages. Framework parser errors can echo input.
        detail = error.detail if type(error) is not StarletteHTTPException else messages.get(
            error.status_code, "The service could not complete the request."
        )
        return JSONResponse(status_code=error.status_code, content={"detail": detail}, headers=error.headers)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, error: RequestValidationError):
        detail = [
            {
                "loc": [item["loc"][0]] if item["loc"] else [],
                "msg": "A required value is missing." if item["type"] == "missing" else "Check the submitted value.",
                "type": item["type"],
            }
            for item in error.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": detail})

    @app.get("/", include_in_schema=False)
    def home():
        return RedirectResponse("/backoffice/")

    app.mount("/backoffice", StaticFiles(directory=BACKOFFICE, html=True), name="backoffice")
    return app


app = create_app()
