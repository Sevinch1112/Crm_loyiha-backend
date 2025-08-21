from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom exception handler for consistent error responses
    """
    response = exception_handler(exc, context)
    
    if response is not None:
        custom_response_data = {
            'error': True,
            'message': 'An error occurred',
            'details': response.data
        }
        
        # Log the error
        logger.error(f"API Error: {exc}", exc_info=True)
        
        response.data = custom_response_data
    
    return response


class BusinessLogicError(Exception):
    """
    Custom exception for business logic errors
    """
    def __init__(self, message, code=None):
        self.message = message
        self.code = code
        super().__init__(self.message)


class RoomBookingConflictError(BusinessLogicError):
    """
    Exception raised when room booking conflicts occur
    """
    pass


class InsufficientPermissionError(BusinessLogicError):
    """
    Exception raised when user doesn't have required permissions
    """
    pass
    