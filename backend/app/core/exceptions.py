from fastapi import Request, status
from fastapi.responses import JSONResponse


class NotFoundError(Exception):
    """Raised when a requested domain entity doesn't exist."""

    def __init__(self, message: str) -> None:
        self.message = message


class ExternalServiceError(Exception):
    """Raised when a dependency we don't control (DB, Groq API) is unreachable or errors."""

    def __init__(self, message: str) -> None:
        self.message = message


class ValidationFailedError(Exception):
    """Raised for domain-level validation failures that aren't simple Pydantic shape checks
    (e.g. a draft missing required fields before it can be saved as a real complaint)."""

    def __init__(self, message: str) -> None:
        self.message = message


async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": exc.message})


async def external_service_error_handler(
    request: Request, exc: ExternalServiceError
) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_502_BAD_GATEWAY, content={"detail": exc.message})


async def validation_failed_handler(
    request: Request, exc: ValidationFailedError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": exc.message}
    )


def register_exception_handlers(app) -> None:  # noqa: ANN001
    app.add_exception_handler(NotFoundError, not_found_handler)
    app.add_exception_handler(ExternalServiceError, external_service_error_handler)
    app.add_exception_handler(ValidationFailedError, validation_failed_handler)
