class ServiceError(Exception):
    """Бизнес-ошибка, которая превращается в HTTP-ответ."""

    status_code: int

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class BadRequestError(ServiceError):
    status_code = 400


class NotFoundError(ServiceError):
    status_code = 404


class ConflictError(ServiceError):
    status_code = 409
