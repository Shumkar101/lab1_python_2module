import os

class ServiceError(Exception):
    def __init__(self, status_code: int, code: str) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code


class ReservationService:
    def __init__(self, initial_stock: dict[str, int]) -> None:
        self._available: dict[str, int] = dict(initial_stock)
        self._active: dict[str, tuple[str, int]] = {}
        self._used_ids: set[str] = set()

    def create_reservation(self, reservation_id: str, sku: str, quantity: int) -> str:
        if reservation_id in self._used_ids:
            raise ServiceError(409, "duplicate_id")
        if sku not in self._available:
            raise ServiceError(404, "unknown_sku")
        if quantity < 1:
            raise ServiceError(422, "invalid_quantity")
        if self._available[sku] < quantity:
            raise ServiceError(409, "insufficient_stock")

        self._available[sku] -= quantity
        self._active[reservation_id] = (sku, quantity)
        self._used_ids.add(reservation_id)
        return reservation_id

    def cancel_reservation(self, reservation_id: str) -> None:
        if reservation_id not in self._active:
            raise ServiceError(404, "not_active")

        sku, quantity = self._active.pop(reservation_id)
        self._available[sku] += quantity

    def get_state(self) -> dict[str, dict[str, int] | list[str]]:
        return {
            "available": dict(self._available),
            "active_ids": sorted(self._active),
        }
