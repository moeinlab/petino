from sqlmodel import SQLModel, Field, Relationship
from pydantic import EmailStr
from datetime import datetime
from typing import Literal, Optional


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
    duration_minutes: int

class Service(ServiceIn , table=True):
    id: int | None = Field(default=None, primary_key=True)
    business_id: int = Field(foreign_key="business.id")   # ← صاحب سرویس
    is_active: bool = True
    business: "Business" = Relationship(back_populates="services")
    bookings: list["Booking"] = Relationship(back_populates="service")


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
    role: str = "owner" # owner/provider/admin
    pets: list["Pet"] = Relationship(back_populates="owner")
    business_profile: Optional["Business"] = Relationship(back_populates="user")
    bookings: list["Booking"] = Relationship(back_populates="owner")

class BusinessIn(SQLModel):
    business_name: str          # "آرایشگاه امیر"
    business_type: str          # "grooming" | "vet" | "boarding" | "daycare"
    address: str 
    phone: str 
    description: str | None = None

class Business(BusinessIn, table=True):
    id: int | None = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="user.id")
    is_verified: bool = False   # ادمین تأیید می‌کنه
    user: User = Relationship(back_populates="business_profile")
    services: list["Service"] = Relationship(back_populates="business")


class BookingIn(SQLModel):
    pet_id: int = Field(foreign_key="pet.id")
    service_id: int = Field(foreign_key="service.id")
    scheduled_at : datetime

class Booking(BookingIn, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    status: str = "pending" # pending/confirmed/done/cancelled
    owner: "User"= Relationship(back_populates= "bookings")
    pet: "Pet"= Relationship(back_populates= "bookings")
    service: "Service"= Relationship(back_populates= "bookings")   

