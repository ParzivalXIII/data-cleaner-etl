"""Custom exception hierarchy for application errors."""

from typing import Any


class AppError(Exception):
    """Base application exception with error code and message."""

    def __init__(
        self,
        message: str,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}

    def __str__(self) -> str:
        base = f"{self.__class__.__name__}: {self.message}"
        if self.error_code:
            base += f" (Code: {self.error_code})"
        if self.details:
            base += f" Details: {self.details}"
        return base


class ValidationError(AppError):
    """Data validation failed. Includes field information if applicable."""

    def __init__(
        self,
        message: str,
        field_name: str | None = None,
        error_code: str = "VALIDATION_ERROR",
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, error_code, details)
        self.field_name = field_name


class NotFoundError(AppError):
    """Resource not found."""

    def __init__(
        self,
        resource_name: str,
        resource_id: int | str,
        error_code: str = "NOT_FOUND",
    ):
        message = f"{resource_name} with ID '{resource_id}' not found."
        super().__init__(message, error_code, {"resource_name": resource_name, "resource_id": resource_id})


class BusinessLogicError(AppError):
    """Business rule violation."""

    pass


class DatabaseError(AppError):
    """Database operation error."""

    pass


class ProcessingError(AppError):
    """ETL processing error."""

    pass