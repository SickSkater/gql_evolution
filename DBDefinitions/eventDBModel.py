import sqlalchemy
import datetime
from sqlalchemy.schema import Column
from sqlalchemy import Uuid, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from .baseDBModel import BaseModel
from .uuid import uuid


class EventPaymentDetails(BaseModel):
    __tablename__ = "event_payment_details"

    id = Column(Uuid, primary_key=True, comment="primary key", default=uuid)
    account_number = Column(String, nullable=True, comment="account number details")
    bank_code = Column(String, nullable=True, comment="bank code details")
    payout = Column(String, nullable=True, comment="payout account / physically")
    sum_amount = Column(String, nullable=True, comment="sum amount details")
    sum_ammount_in_weeks = Column(String, nullable=True, comment="sum amount in weeks details")
    rpp_total = Column(String, nullable=True, comment="RPP total details")
    rpp_social = Column(String, nullable=True, comment="RPP social details")
    rpp_health = Column(String, nullable=True, comment="RPP health details")

    # backref to owning EventModel (one-to-one)
    event = relationship("EventModel", back_populates="payment_details", uselist=False)


class EventWorkDetails(BaseModel):
    __tablename__ = "event_work_details"

    id = Column(Uuid, primary_key=True, comment="primary key", default=uuid)
    hours_per_week = Column(String, nullable=True, comment="worked hours per week")
    range_of_work = Column(String, nullable=True, comment="range of work in different units")
    range_of_work_unit = Column(String, nullable=True, comment="unit of range of work")
    work_task = Column(String, nullable=True, comment="work task details")
    start_of_work = Column(DateTime, nullable=True, comment="start of work date")
    monthly_salary = Column(String, nullable=True, comment="monthly salary amount")
    place_of_work = Column(String, nullable=True, comment="place of work details")
    bonus_per_part = Column(String, nullable=True, comment="bonus per part of work done")
    working_hours = Column(String, nullable=True, comment="working hours details")
    range_of_holidays = Column(String, nullable=True, comment="holiday details")
    travel_expenses = Column(String, nullable=True, comment="travel expenses details")
    working_conditions = Column(String, nullable=True, comment="working conditions details")
    classified_information = Column(String, nullable=True, comment="classified information details")
    confidentiality_level = Column(String, nullable=True, comment="confidentiality level details")
    author_rules = Column(String, nullable=True, comment="author rules details")
    place_of_handover = Column(String, nullable=True, comment="place of handover details")
    responsible_person = Column(String, nullable=True, comment="responsible person details")

    # backref to owning EventModel (one-to-one)
    event = relationship("EventModel", back_populates="work_details", uselist=False)


class EventModel(BaseModel):
    __tablename__ = "events"

    id = Column(Uuid, primary_key=True, comment="primary key", default=uuid)
    name = Column(String, comment="name / label of the event")

    startdate = Column(DateTime, comment="when the event should start")
    enddate = Column(DateTime, comment="when the event should end")
    # custom field for the event
    customfield = Column(String, comment="custom field for the event")

    master_id = Column(
        ForeignKey("events.id"), index=True, nullable=True,
        comment="event which owns this event")

    lastchange = Column(DateTime, default=datetime.datetime.now)

    # Keep only core event fields here. Payment/work-specific fields are in dedicated tables.

    # One-to-one relationships to detail tables
    payment_details_id = Column(Uuid, ForeignKey("event_payment_details.id"), nullable=True, comment="FK to payment details")
    payment_details = relationship("EventPaymentDetails", back_populates="event", uselist=False)

    work_details_id = Column(Uuid, ForeignKey("event_work_details.id"), nullable=True, comment="FK to work details")
    work_details = relationship("EventWorkDetails", back_populates="event", uselist=False)

    # Additional general-purpose fields (left intentionally minimal)
    address = Column(String, comment="address details", nullable=True)