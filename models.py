from datetime import date, datetime, time
from typing import Literal, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import EmailStr, model_validator
from sqlmodel import Field, Relationship, SQLModel
from sqlalchemy import CheckConstraint, DateTime, UniqueConstraint


class PetIn(SQLModel):
    name: str
    species: str
    breed: str
    age: int


class PetUpdate(SQLModel):
    name: Optional[str] = None
    species: Optional[str] = None
    breed: Optional[str] = None
    age: Optional[int] = None


NON_NULLABLE_FIELDS: set[str] = {"name", "species", "breed", "age"}


class Pet(PetIn, table=True):
    id: int | None = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="user.id")
    owner: "User" = Relationship(back_populates="pets")
    bookings: list["Booking"] = Relationship(back_populates="pet")


class ServiceIn(SQLModel):
    name: str
    description: str | None = None
    price: float
    duration_minutes: int = Field(gt=0)
    # Used only by daycare services. Boarding capacity is date-specific.
    capacity_per_slot: int | None = Field(default=None, gt=0)


class Service(ServiceIn, table=True):
    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id")
    is_active: bool = True
    business: "Business" = Relationship(back_populates="services")
    bookings: list["Booking"] = Relationship(back_populates="service")
    daily_capacities: list["ServiceDailyCapacity"] = Relationship(
        back_populates="service",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    unavailable_dates: list["ServiceUnavailableDate"] = Relationship(
        back_populates="service",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


class UserIn(SQLModel):
    fullname: str
    username: str
    password: str
    email: EmailStr
    phone: str


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    fullname: str
    username: str
    email: EmailStr
    phone: str
    hashed_password: str = Field(exclude=True)
    is_active: bool = True
    role: str = "owner"  # owner/provider/admin
    pets: list["Pet"] = Relationship(back_populates="owner")
    business_profile: Optional["Business"] = Relationship(back_populates="user")
    bookings: list["Booking"] = Relationship(back_populates="owner")


class BusinessIn(SQLModel):
    business_name: str
    business_type: str  # grooming | vet | boarding | daycare
    address: str
    phone: str
    description: str | None = None
    timezone: str = "Asia/Tehran"

    @model_validator(mode="after")
    def validate_timezone(self):
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("timezone must be a valid IANA timezone name")
        return self


class Business(BusinessIn, table=True):
    id: int | None = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="user.id")
    is_verified: bool = False
    user: User = Relationship(back_populates="business_profile")
    services: list["Service"] = Relationship(back_populates="business")
    working_hours: list["WorkingHour"] = Relationship(
        back_populates="business",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


class WorkingHourInput(SQLModel):
    weekday: int = Field(ge=0, le=6, description="Monday=0 ... Sunday=6")
    open_time: time
    close_time: time

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.open_time >= self.close_time:
            raise ValueError("close_time must be later than open_time")
        return self


class WorkingHour(WorkingHourInput, table=True):
    __tablename__ = "working_hour"
    __table_args__ = (
        UniqueConstraint("business_id", "weekday", name="uq_working_hour_business_weekday"),
        CheckConstraint("weekday >= 0 AND weekday <= 6", name="ck_working_hour_weekday_range"),
        CheckConstraint("open_time < close_time", name="ck_working_hour_valid_range"),
    )
    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id", index=True)
    business: Business = Relationship(back_populates="working_hours")


class ServiceDailyCapacityInput(SQLModel):
    capacity: int = Field(gt=0)


class ServiceDailyCapacity(SQLModel, table=True):
    __tablename__ = "service_daily_capacity"
    __table_args__ = (
        UniqueConstraint("service_id", "capacity_date", name="uq_service_daily_capacity_date"),
        CheckConstraint("capacity > 0", name="ck_service_daily_capacity_positive"),
    )
    id: int | None = Field(default=None, primary_key=True)
    service_id: int = Field(foreign_key="service.id", index=True)
    capacity_date: date
    capacity: int = Field(gt=0)
    service: Service = Relationship(back_populates="daily_capacities")


class ServiceUnavailableDate(SQLModel, table=True):
    __tablename__ = "service_unavailable_date"
    __table_args__ = (
        UniqueConstraint("service_id", "unavailable_date", name="uq_service_unavailable_date"),
    )
    id: int | None = Field(default=None, primary_key=True)
    service_id: int = Field(foreign_key="service.id", index=True)
    unavailable_date: date
    service: Service = Relationship(back_populates="unavailable_dates")


class BookingIn(SQLModel):
    pet_id: int = Field(foreign_key="pet.id")
    service_id: int = Field(foreign_key="service.id")
    # scheduled_at is retained temporarily for compatibility with existing clients/data.
    # New appointment requests should send start_at; boarding requests send check-in/out dates.
    scheduled_at: datetime | None = None
    start_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    check_in_date: date | None = None
    check_out_date: date | None = None


class Booking(BookingIn, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    end_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    status: str = "pending"  # pending/confirmed/done/cancelled
    owner: "User" = Relationship(back_populates="bookings")
    pet: "Pet" = Relationship(back_populates="bookings")
    service: "Service" = Relationship(back_populates="bookings")


class BookingListResponse(SQLModel):
    total: int
    items: list[Booking]
