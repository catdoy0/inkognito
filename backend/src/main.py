from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.body_limit import RequestBodyLimitMiddleware
from starlette.responses import JSONResponse

from src.config import (
    APP_ENV,
    CORS_ORIGINS,
    IS_DEVELOPMENT,
    MAX_REQUEST_BODY_SIZE_BYTES,
    validate_config,
)
from src.database import assert_database_ready, ensure_default_super_admin
from src.modules.storage import delete_completed_print_request_uploads
from src.routes.auth import router as auth_router
from src.routes.dev import router as dev_router
from src.routes.paper_sizes import router as paper_sizes_router
from src.routes.print_requests import router as print_requests_router
from src.routes.printers import router as printers_router

# from src.routes.payments import router as payments_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_config()
    if not assert_database_ready():
        raise RuntimeError("Database is not ready; apply migrations before startup")

    ensure_default_super_admin()
    delete_completed_print_request_uploads()

    development_mode = "ENABLED" if IS_DEVELOPMENT else "DISABLED"
    print(f"""
        {app.title} ({APP_ENV})
        Development mode: {development_mode}
            """)
    yield
    print("closing...")


app = FastAPI(
    lifespan=lifespan,
    title="Inkognito API",
    description="API for the Inkognito self-service printing system.",
    version="0.1.0",
    docs_url="/docs" if IS_DEVELOPMENT else None,
    redoc_url="/redoc" if IS_DEVELOPMENT else None,
    openapi_url="/openapi.json" if IS_DEVELOPMENT else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    RequestBodyLimitMiddleware,
    max_body_size=MAX_REQUEST_BODY_SIZE_BYTES,
)

app.include_router(auth_router, prefix="/auth")
app.include_router(print_requests_router)
app.include_router(paper_sizes_router)
app.include_router(printers_router)
if IS_DEVELOPMENT:
    app.include_router(dev_router, prefix="/dev")
# app.include_router(payments_router, prefix="/payments")


@app.get("/")
def root():
    return JSONResponse(status_code=200, content={"message" : "🗿"}) 

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
    )

