import json
import os
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StrictInt, StrictStr

from service import ReservationService, ServiceError

DEFAULT_CONFIG_PATH = "examples/config.json"


class ReservationCreate(BaseModel):
    id: Annotated[StrictStr, Field(pattern=r"^[A-Za-z0-9_-]+$")]
    sku: StrictStr
    quantity: StrictInt


def load_stock(config_path: str | Path) -> dict[str, int]:
    with Path(config_path).open(encoding="utf-8") as file:
        data = json.load(file)
    return dict(data["stock"])


def create_app(config_path: str | Path | None = None) -> FastAPI:
    path = (
        config_path
        if config_path is not None
        else os.environ.get("APP_CONFIG", DEFAULT_CONFIG_PATH)
    )
    service = ReservationService(load_stock(path))

    application = FastAPI(title="Последняя коробка — Магазин «Третий ход»")

    @application.exception_handler(ServiceError)
    def handle_service_error(_request: Request, exc: ServiceError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.code})

    @application.post("/reservations", status_code=status.HTTP_201_CREATED)
    def create_reservation(payload: ReservationCreate) -> dict[str, str]:
        reservation_id = service.create_reservation(
            payload.id, payload.sku, payload.quantity
        )
        return {"id": reservation_id}

    @application.delete(
        "/reservations/{reservation_id}",
        status_code=status.HTTP_204_NO_CONTENT,
    )
    def delete_reservation(reservation_id: str) -> Response:
        service.cancel_reservation(reservation_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @application.get("/state", status_code=status.HTTP_200_OK)
    def get_state() -> dict[str, dict[str, int] | list[str]]:
        return service.get_state()

    return application


app = create_app()
