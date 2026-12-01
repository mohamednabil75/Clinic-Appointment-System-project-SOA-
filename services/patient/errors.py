def error_response(code, message, status):
    return {"error": {"code": code, "message": message}}, status