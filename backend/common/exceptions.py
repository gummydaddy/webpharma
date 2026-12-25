from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None

    detail = response.data
    message = "Request failed"
    errors = detail

    if isinstance(detail, dict):
        if "detail" in detail:
            message = str(detail["detail"])
            errors = {}
        else:
            message = "Validation failed"
    elif isinstance(detail, list):
        message = str(detail[0]) if detail else "Validation failed"
        errors = {"non_field_errors": detail}

    response.data = {
        "success": False,
        "message": message,
        "errors": errors,
    }
    return response
