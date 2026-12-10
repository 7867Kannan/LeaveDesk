from datetime import date, datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    Date,
    DateTime,
    ForeignKey,
    Text
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


# --------------------------------------------------
# USER MODEL
# --------------------------------------------------

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        index=True,
        nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    manager_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True
    )

    # Employee's manager
    manager: Mapped["User | None"] = relationship(
        "User",
        remote_side="User.id",
        back_populates="employees",
        foreign_keys=[manager_id]
    )

    # Employees reporting to this manager
    employees: Mapped[list["User"]] = relationship(
        "User",
        back_populates="manager",
        foreign_keys=[manager_id]
    )

    # Leave requests submitted by this user
    leave_requests: Mapped[list["LeaveRequest"]] = relationship(
        "LeaveRequest",
        back_populates="employee",
        foreign_keys="LeaveRequest.user_id"
    )

    # WFH requests submitted by this user
    wfh_requests: Mapped[list["WFHRequest"]] = relationship(
        "WFHRequest",
        back_populates="employee",
        foreign_keys="WFHRequest.user_id"
    )


# --------------------------------------------------
# LEAVE REQUEST MODEL
# --------------------------------------------------

class LeaveRequest(Base):
    __tablename__ = "leave_requests"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    leave_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    duration_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    half: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    hours: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="PENDING",
        nullable=False
    )

    decided_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True
    )

    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    decision_comment: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Employee who submitted the request
    employee: Mapped["User"] = relationship(
        "User",
        back_populates="leave_requests",
        foreign_keys=[user_id]
    )

    # Manager who approved or rejected the request
    decider: Mapped["User | None"] = relationship(
        "User",
        foreign_keys=[decided_by]
    )


# --------------------------------------------------
# WORK-FROM-HOME REQUEST MODEL
# --------------------------------------------------

class WFHRequest(Base):
    __tablename__ = "wfh_requests"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="PENDING",
        nullable=False
    )

    decided_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True
    )

    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    decision_comment: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Employee who submitted the request
    employee: Mapped["User"] = relationship(
        "User",
        back_populates="wfh_requests",
        foreign_keys=[user_id]
    )

    # Manager who approved or rejected the request
    decider: Mapped["User | None"] = relationship(
        "User",
        foreign_keys=[decided_by]
    )