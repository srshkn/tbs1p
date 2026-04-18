import re
from datetime import time
from typing import Any
from uuid import UUID

from pydantic import Field, field_serializer, field_validator, model_validator

from app.schemas.schemas import APIModel

HHMM_PATTERN = re.compile(r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$")


def parse_hhmm(value: str) -> time:
    if not HHMM_PATTERN.fullmatch(value):
        raise ValueError("time must be in HH:MM format")
    hour_str, minute_str = value.split(":")
    return time(hour=int(hour_str), minute=int(minute_str))


class ScheduleCreate(APIModel):
    days_of_week: list[int] = Field(..., min_length=1)
    start_time: str
    end_time: str

    @field_validator("days_of_week")
    @classmethod
    def validate_days_of_week(cls, value: list[int]) -> list[int]:
        if not value:
            raise ValueError("daysOfWeek must not be empty")
        if len(set(value)) != len(value):
            raise ValueError("daysOfWeek must not contain duplicates")
        for day in value:
            if day < 1 or day > 7:
                raise ValueError("each day must be in range 1..7")
        return value

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_hhmm(cls, value: str) -> str:
        parse_hhmm(value)
        return value

    @model_validator(mode="after")
    def validate_range(self) -> "ScheduleCreate":
        start = parse_hhmm(self.start_time)
        end = parse_hhmm(self.end_time)
        if start >= end:
            raise ValueError("startTime must be less than endTime")
        return self


class Schedule(APIModel):
    id: int
    room_id: UUID
    days_of_week: list[int]
    start_time: time
    end_time: time

    @field_serializer("start_time", "end_time")
    def serialize_time(self, value: time, _info: Any) -> str:
        return value.strftime("%H:%M")


class ScheduleResponse(APIModel):
    schedule: Schedule
