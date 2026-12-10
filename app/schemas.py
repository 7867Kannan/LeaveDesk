from datetime import date, datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    field_validator,
    model_validator,
)


# ==================================================
# AUTHENTICATION SCHEMAS
# ==================================================

class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str
    manager_id: int | None

    model_config = ConfigDict(from_attributes=True)


# ==================================================
# LEAVE SCHEMAS
# ==================================================

class LeaveCreate(BaseModel):
    date: date
    leave_type: Literal["CASUAL", "SICK", "EARNED"]
    duration_type: Literal["FULL_DAY", "HALF_DAY", "HOURS"]
    half: Literal["FIRST_HALF", "SECOND_HALF"] | None = None
    hours: StrictInt | None = None
    reason: str | None = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_duration(self):
        if self.duration_type == "FULL_DAY":
            if self.half is not None or self.hours is not None:
                raise ValueError(
                    "FULL_DAY cannot contain half or hours"
                )

        elif self.duration_type == "HALF_DAY":
            if self.half is None:
                raise ValueError(
                    "half is required for HALF_DAY"
                )

            if self.hours is not None:
                raise ValueError(
                    "hours is not allowed for HALF_DAY"
                )

        elif self.duration_type == "HOURS":
            if self.hours not in (1, 2, 3):
                raise ValueError(
                    "hours must be 1, 2, or 3"
                )

            if self.half is not None:
                raise ValueError(
                    "half is not allowed for HOURS"
                )

        return self


class LeaveResponse(BaseModel):
    id: int
    user_id: int
    date: date
    leave_type: str
    duration_type: str
    half: str | None
    hours: int | None
    reason: str | None
    status: str
    decided_by: int | None
    decided_at: datetime | None
    decision_comment: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==================================================
# WORK-FROM-HOME SCHEMAS
# ==================================================

class WFHCreate(BaseModel):
    start_date: date
    end_date: date
    reason: str | None = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end_date < self.start_date:
            raise ValueError(
                "end_date cannot be before start_date"
            )

        working_days = sum(
            1
            for day_number in range(
                (self.end_date - self.start_date).days + 1
            )
            if (
                self.start_date.replace(day=self.start_date.day)
            )
        )

        # Count Monday to Friday, inclusive
        working_days = sum(
            1
            for offset in range(
                (self.end_date - self.start_date).days + 1
            )
            if (
                self.start_date.weekday() + offset
            ) % 7 < 5
        )

        if working_days > 2:
            raise ValueError(
                "WFH cannot exceed 2 working days"
            )

        return self


class WFHResponse(BaseModel):
    id: int
    user_id: int
    start_date: date
    end_date: date
    reason: str | None
    status: str
    decided_by: int | None
    decided_at: datetime | None
    decision_comment: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==================================================
# MANAGER DECISION SCHEMAS
# ==================================================

class DecisionRequest(BaseModel):
    comment: str | None = None


class RejectionRequest(BaseModel):
    comment: str = Field(min_length=5)

    @field_validator("comment")
    @classmethod
    def validate_comment(cls, value):
        value = value.strip()

        if len(value) < 5:
            raise ValueError(
                "Rejection comment must contain at least 5 characters"
            )

        return value