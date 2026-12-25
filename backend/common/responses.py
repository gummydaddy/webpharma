from rest_framework import status
from rest_framework.response import Response


def success_response(data=None, message: str = "Request completed successfully", meta=None, http_status: int = status.HTTP_200_OK) -> Response:
    return Response(
        {
            "success": True,
            "message": message,
            "data": data if data is not None else {},
            "meta": meta if meta is not None else {},
        },
        status=http_status,
    )


def error_response(message: str = "Request failed", errors=None, http_status: int = status.HTTP_400_BAD_REQUEST) -> Response:
    return Response(
        {
            "success": False,
            "message": message,
            "errors": errors if errors is not None else {},
        },
        status=http_status,
    )
