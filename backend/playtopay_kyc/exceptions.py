from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def _first_message(detail):
    if isinstance(detail, dict):
        for value in detail.values():
            return _first_message(value)
        return "Invalid request."
    if isinstance(detail, list):
        return _first_message(detail[0]) if detail else "Invalid request."
    return str(detail)


def custom_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        messages = exc.messages if hasattr(exc, "messages") else [str(exc)]
        return Response(
            {"error": messages[0], "code": "VALIDATION_ERROR"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, Http404):
        return Response(
            {"error": "Not found.", "code": "NOT_FOUND"},
            status=status.HTTP_404_NOT_FOUND,
        )

    response = exception_handler(exc, context)
    if response is None:
        return None

    detail = response.data.get("detail", response.data) if isinstance(response.data, dict) else response.data
    message = _first_message(detail)

    code = "ERROR"
    if isinstance(exc, exceptions.NotAuthenticated):
        code = "NOT_AUTHENTICATED"
    elif isinstance(exc, exceptions.PermissionDenied):
        code = "PERMISSION_DENIED"
    elif isinstance(exc, exceptions.AuthenticationFailed):
        code = "AUTHENTICATION_FAILED"
    elif isinstance(exc, exceptions.ValidationError):
        code = "VALIDATION_ERROR"
    elif response.status_code == 404:
        code = "NOT_FOUND"

    response.data = {"error": message, "code": code}
    return response
