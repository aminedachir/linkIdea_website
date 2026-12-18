"""Uniform JSON error responses: {"error": {"code": ..., "message": ..., "details": ...}}."""
from flask import jsonify
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, message: str, status: int = 400, code: str = "bad_request", details=None):
        super().__init__(message)
        self.message, self.status, self.code, self.details = message, status, code, details


def error_response(message, status, code, details=None):
    body = {"error": {"code": code, "message": message}}
    if details is not None:
        body["error"]["details"] = details
    return jsonify(body), status


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def _api_error(e):
        return error_response(e.message, e.status, e.code, e.details)

    @app.errorhandler(HTTPException)
    def _http_error(e):
        return error_response(e.description, e.code, e.name.lower().replace(" ", "_"))

    @app.errorhandler(Exception)
    def _unhandled(e):
        app.logger.exception("Unhandled error")
        return error_response("Internal server error", 500, "server_error")
