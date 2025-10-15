import logging
from functools import cache
from DBDefinitions import (
    EventModel, EventUserModel, EventPaymentDetails, EventWorkDetails
    )
from sqlalchemy.future import select


import os
import json
from uoishelpers.feeders import ImportModels
import datetime
import uuid

def get_demodata():

    def datetime_parser(json_dict):
        # safe parser: try datetimes only for known keys, try UUID parsing only when valid
        for (key, value) in list(json_dict.items()):
            # parse known datetime-like keys into naive datetime objects
            if key in ["startdate", "enddate", "lastchange", "created", "start_of_work"]:
                dateValueWOtzinfo = None
                if value is not None:
                    try:
                        dateValue = datetime.datetime.fromisoformat(value)
                        dateValueWOtzinfo = dateValue.replace(tzinfo=None)
                    except Exception:
                        logging.debug(f'jsonconvert Error "{key}": "{value}"')
                        dateValueWOtzinfo = None

                json_dict[key] = dateValueWOtzinfo

            # try to parse UUID-like strings, but ignore if invalid
            if key == "id" or key.endswith("_id"):
                try:
                    if isinstance(value, str):
                        json_dict[key] = str(uuid.UUID(value))
                except Exception:
                    # keep original value as-is when not a valid UUID
                    pass
        return json_dict


    with open("./systemdata.json", "r", encoding='utf-8') as f:
        jsonData = json.load(f, object_hook=datetime_parser)

    # map flat payment/work fields into nested objects to match new models
    payment_keys = {
        "account_number", "bank_code", "payout", "sum_amount",
        "sum_ammount_in_weeks", "rpp_total", "rpp_social", "rpp_health"
    }
    work_keys = {
        "hours_per_week", "range_of_work", "range_of_work_unit", "work_task",
        "start_of_work", "monthly_salary", "place_of_work", "bonus_per_part",
        "working_hours", "range_of_holidays", "travel_expenses", "working_conditions",
        "classified_information", "confidentiality_level", "author_rules",
        "place_of_handover", "responsible_person"
    }

    events = jsonData.get("events") if isinstance(jsonData, dict) else None
    if isinstance(events, list):
        for ev in events:
            if not isinstance(ev, dict):
                continue
            payment = {}
            work = {}
            for k in list(ev.keys()):
                if k in payment_keys:
                    payment[k] = ev.pop(k)
                if k in work_keys:
                    work[k] = ev.pop(k)

            if payment:
                # only add if non-empty and not already present
                if "payment_details" not in ev:
                    ev["payment_details"] = payment
            if work:
                if "work_details" not in ev:
                    ev["work_details"] = work

    return jsonData

async def initDB(asyncSessionMaker):

    defaultNoDemo = "False"
    default = "True"
    dbModels = []
    if not(default == os.environ.get("DEMO", defaultNoDemo)):
        dbModels = dbModels + [
            EventModel,
            EventUserModel,
            EventPaymentDetails,
            EventWorkDetails,
        ]

    jsonData = get_demodata()

    # Manual seeding: create payment/work detail rows and events so FKs are set
    events = jsonData.get("events") if isinstance(jsonData, dict) else None
    event_users = jsonData.get("event_users") if isinstance(jsonData, dict) else None

    def to_uuid(val):
        try:
            if isinstance(val, str):
                return uuid.UUID(val)
        except Exception:
            return None
        return val

    datetime_keys = {"startdate", "enddate", "lastchange", "created", "start_of_work"}

    async with asyncSessionMaker() as session:
        # insert payment/work details and events
        if isinstance(events, list):
            for ev in events:
                if not isinstance(ev, dict):
                    continue
                pd = ev.pop("payment_details", None)
                wd = ev.pop("work_details", None)

                # create payment detail row if present
                pd_obj = None
                if isinstance(pd, dict):
                    pd_obj = EventPaymentDetails()
                    for k, v in pd.items():
                        # assign attribute if exists on model
                        if hasattr(pd_obj, k):
                            # coerce datetime-like strings into datetime objects
                            if isinstance(v, str) and k in datetime_keys:
                                try:
                                    dv = datetime.datetime.fromisoformat(v)
                                    v = dv.replace(tzinfo=None)
                                except Exception:
                                    pass
                            setattr(pd_obj, k, v)
                    # preserve id if provided
                    if ev.get("payment_details_id") is None and pd.get("id"):
                        try:
                            pd_obj.id = to_uuid(pd.get("id"))
                        except Exception:
                            pass
                    session.add(pd_obj)
                    await session.flush()

                # create work detail row if present
                wd_obj = None
                if isinstance(wd, dict):
                    wd_obj = EventWorkDetails()
                    for k, v in wd.items():
                        if hasattr(wd_obj, k):
                            # coerce datetime-like strings into datetime objects
                            if isinstance(v, str) and k in datetime_keys:
                                try:
                                    dv = datetime.datetime.fromisoformat(v)
                                    v = dv.replace(tzinfo=None)
                                except Exception:
                                    pass
                            setattr(wd_obj, k, v)
                    if ev.get("work_details_id") is None and wd.get("id"):
                        try:
                            wd_obj.id = to_uuid(wd.get("id"))
                        except Exception:
                            pass
                    session.add(wd_obj)
                    await session.flush()

                # create event row
                ev_obj = EventModel()
                for k, v in ev.items():
                    if hasattr(ev_obj, k):
                        # convert id fields to UUID objects when necessary
                        if k == "id":
                            uid = to_uuid(v)
                            if uid is not None:
                                setattr(ev_obj, k, uid)
                            else:
                                setattr(ev_obj, k, v)
                        else:
                            # coerce datetime-like strings into datetime objects for event fields
                            if isinstance(v, str) and k in datetime_keys:
                                try:
                                    dv = datetime.datetime.fromisoformat(v)
                                    v = dv.replace(tzinfo=None)
                                except Exception:
                                    pass
                            setattr(ev_obj, k, v)

                if pd_obj is not None:
                    ev_obj.payment_details_id = pd_obj.id
                if wd_obj is not None:
                    ev_obj.work_details_id = wd_obj.id

                session.add(ev_obj)

        # insert event_users if present
        if isinstance(event_users, list):
            for eu in event_users:
                if not isinstance(eu, dict):
                    continue
                eu_obj = EventUserModel()
                for k, v in eu.items():
                    if hasattr(eu_obj, k):
                        if k in ("id", "event_id", "user_id"):
                            uid = to_uuid(v)
                            if uid is not None:
                                setattr(eu_obj, k, uid)
                            else:
                                setattr(eu_obj, k, v)
                        else:
                            setattr(eu_obj, k, v)
                session.add(eu_obj)

        # commit all inserted rows
        await session.commit()

    # legacy: keep call to ImportModels for other types if needed (no-op if handled)
    # await ImportModels(asyncSessionMaker, dbModels, jsonData)
    pass