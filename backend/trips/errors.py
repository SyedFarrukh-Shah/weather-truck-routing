"""Errors raised by providers and services, mapped to HTTP responses in the API layer."""


class ProviderError(Exception):
    """An upstream service (routing, geocoding, weather) failed or is not configured."""

    def __init__(self, message: str, status: int = 502, code: str = "provider_error"):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code


class PlanError(Exception):
    """The request is valid but cannot be planned (e.g. no route between the places)."""

    def __init__(self, message: str, status: int = 422, code: str = "plan_error"):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
