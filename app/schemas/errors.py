from enum import Enum

from app.schemas.schemas import APIModel


class ErrorCode(str, Enum):
    INVALID_REQUEST = "INVALID_REQUEST"
    UNAUTHORIZED = "UNAUTHORIZED"
    NOT_FOUND = "NOT_FOUND"
    ROOM_NOT_FOUND = "ROOM_NOT_FOUND"
    SLOT_NOT_FOUND = "SLOT_NOT_FOUND"
    SLOT_ALREADY_BOOKED = "SLOT_ALREADY_BOOKED"
    BOOKING_NOT_FOUND = "BOOKING_NOT_FOUND"
    FORBIDDEN = "FORBIDDEN"
    SCHEDULE_EXISTS = "SCHEDULE_EXISTS"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class ErrorBody(APIModel):
    code: ErrorCode
    message: str


class ErrorResponse(APIModel):
    error: ErrorBody


class InternalErrorBody(APIModel):
    code: str = "INTERNAL_ERROR"
    message: str


class InternalErrorResponse(APIModel):
    error: InternalErrorBody
