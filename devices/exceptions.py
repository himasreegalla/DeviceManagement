import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


logger = logging.getLogger(__name__)


class ConflictError(APIException):

    status_code = status.HTTP_409_CONFLICT
    default_detail = "Resource conflict."
    default_code = "conflict"


def custom_exception_handler(exc, context):

    response = exception_handler(exc, context)

    if response is None:
        logger.error(
            "Unexpected API error",
            exc_info=(
                type(exc),
                exc,
                exc.__traceback__
            )
        )

        return Response(
            {
                "success": False,
                "message": "Internal server error",
                "errors": {
                    "non_field_errors": [
                        "An unexpected error occurred."
                    ]
                }
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    messages = {
        400: "Validation failed",
        401: "Authentication required",
        403: "Permission denied",
        404: "Device not found",
        405: "Method not allowed",
        409: "Conflict",
        415: "Unsupported media type",
        429: "Too many requests",
    }

    original_data = response.data

    errors = {}

    if isinstance(original_data, dict):

        for key, value in original_data.items():

            if key == "detail":
                key = "non_field_errors"

            if isinstance(value, list):
                errors[key] = [
                    str(item) for item in value
                ]

            else:
                errors[key] = [str(value)]

    elif isinstance(original_data, list):

        errors["non_field_errors"] = [
            str(item) for item in original_data
        ]

    else:

        errors["non_field_errors"] = [
            str(original_data)
        ]

    response.data = {
        "success": False,
        "message": messages.get(
            response.status_code,
            "Request failed"
        ),
        "errors": errors
    }

    return response