"""Pydantic models for the AtliQ Health appointments API."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

Status = Literal["scheduled", "completed", "cancelled", "no_show"]


class AppointmentIn(BaseModel):
    patient_id: str
    doctor_id: str
    appointment_date: date
    fee: float = Field(gt=0)
    status: Status = "scheduled"


class StatusUpdate(BaseModel):
    status: Status


class AppointmentOut(BaseModel):
    appointment_id: str
    patient_id: str
    doctor_id: str
    appointment_date: str
    fee: float
    status: Status
