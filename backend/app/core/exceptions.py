from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError
from app.core.logging import logger

class TwinOpsException(Exception):
    """Base exception for TwinOps-AI application."""
    def __init__(self, message: str, status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR):
        self.message = message
        self.status_code = status_code
        super().__init__(message)

class ResourceNotFoundException(TwinOpsException):
    def __init__(self, message: str = "Requested resource not found"):
        super().__init__(message, status_code=status.HTTP_404_NOT_FOUND)

class CloudConnectorException(TwinOpsException):
    def __init__(self, message: str = "Cloud connector error occurred"):
        super().__init__(message, status_code=status.HTTP_502_BAD_GATEWAY)

class KnowledgeGraphException(TwinOpsException):
    def __init__(self, message: str = "Knowledge graph operation failed"):
        super().__init__(message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

class AgentException(TwinOpsException):
    def __init__(self, message: str = "Multi-Agent AI processing error"):
        super().__init__(message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

async def twinops_exception_handler(request: Request, exc: TwinOpsException):
    logger.warning(f"TwinOpsException [{request.method} {request.url.path}]: {exc.message}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.__class__.__name__,
            "message": exc.message,
            "status_code": exc.status_code
        }
    )

async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.error(f"Database Error [{request.method} {request.url.path}]: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "DatabaseError",
            "message": "A database operation error occurred. Please check database connection or inputs.",
            "status_code": 500
        }
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(f"Validation Error [{request.method} {request.url.path}]: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "ValidationError",
            "message": "Invalid request parameters or payload format.",
            "details": exc.errors(),
            "status_code": 422
        }
    )

async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled Server Error [{request.method} {request.url.path}]: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "InternalServerError",
            "message": "An unexpected internal server error occurred.",
            "status_code": 500
        }
    )
