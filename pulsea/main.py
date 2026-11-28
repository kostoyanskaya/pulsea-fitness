import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine

from pulsea.database import init_db
from pulsea.exceptions import ServiceError
from pulsea.routers import clients, plans

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///pulsea.db")


def create_app(database_url: str = DATABASE_URL) -> FastAPI:
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        init_db(engine)
        yield
        engine.dispose()

    app = FastAPI(title="Pulsea", lifespan=lifespan)
    app.state.engine = engine
    app.include_router(plans.router)
    app.include_router(clients.router)

    @app.exception_handler(ServiceError)
    async def handle_service_error(
        _: Request, exc: ServiceError
    ) -> JSONResponse:
        return JSONResponse({"detail": exc.detail}, exc.status_code)

    return app


app = create_app()
