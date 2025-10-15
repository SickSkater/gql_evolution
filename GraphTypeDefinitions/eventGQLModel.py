import uuid
import strawberry
import datetime
import typing
import asyncio

from utils.Dataloaders import getLoadersFromInfo
from utils.Dataloaders import is_verified_user

UserGQLModel = typing.Annotated["UserGQLModel", strawberry.lazy(".userGQLModel")]

@strawberry.federation.type(
    keys=["id"],
    description="""Entity representing an object""",
)
class EventGQLModel:
    @classmethod
    async def resolve_reference(cls, info: strawberry.types.Info, id: uuid.UUID):
        result = None
        if id is not None: 
            loaders = getLoadersFromInfo(info)
            eventloader = loaders.events
            result = await eventloader.load(id=id)

        return result
    
    @strawberry.field(description="""Custom field master""")
    async def custom_master(self, info: strawberry.types.Info) -> typing.Union["EventGQLModel", None]:
        if (self.master_id is None):
            result = None
        else:
            result = await EventGQLModel.resolve_reference(info=info, id=self.master_id)
        return result

    @strawberry.field(description="""Custom field test""")
    def customfield(self) -> str:
        return self.customfield

    @strawberry.field(description="""Primary key""")
    def id(self) -> uuid.UUID:
        return self.id

    @strawberry.field(description="""Name / label of the event""")
    def name(self) -> str:
        return self.name

    @strawberry.field(description="""Moment when the event starts""")
    def startdate(self) -> datetime.datetime:
        return self.startdate

    @strawberry.field(description="""Moment when the event ends""")
    def enddate(self) -> datetime.datetime:
        return self.enddate

    @strawberry.field(description="""Timestamp / token""")
    def lastchange(self) -> typing.Optional[datetime.datetime]:
        return self.lastchange

    from .permissions import SensitiveInfo
    @strawberry.field(
        permission_classes=[SensitiveInfo],
        description="""This information is hidden from unathorized users""")
    def sensitive_msg(self) -> typing.Optional[str]:
        return "sensitive information"

    @strawberry.field(description="""event which contains this event (aka semester of this lesson)""")
    async def master_event(self, info: strawberry.types.Info) -> typing.Union["EventGQLModel", None]:
        if (self.masterevent_id is None):
            result = None
        else:
            result = await EventGQLModel.resolve_reference(info=info, id=self.masterevent_id)
        return result

    @strawberry.field(description="""events which are contained by this event (aka all lessons for the semester)""")
    async def sub_events(self, info: strawberry.types.Info) -> typing.List["EventGQLModel"]:
        loaders = getLoadersFromInfo(info)
        eventloader = loaders.events
        result = await eventloader.filter_by(masterevent_id=self.id)
        return result

    @strawberry.field(description="""users participating on the event""")
    async def users(self, info: strawberry.types.Info) -> typing.List["UserGQLModel"]:
        loaders = getLoadersFromInfo(info)
        loader = loaders.eventusers
        rows = await loader.filter_by(event_id=self.id)
        
        userids = (row.user_id for row in rows)
        futureusers = (UserGQLModel.resolve_reference(id=id) for id in userids)
        users = await asyncio.gather(*futureusers)
        return users

    @strawberry.field(description="Payment details (camelCase)")
    async def paymentDetails(self, info: strawberry.types.Info, userId: typing.Optional[uuid.UUID] = None) -> typing.Optional["PaymentDetailsGQL"]:
        loaders = getLoadersFromInfo(info)
        loader = loaders.paymentDetails
        pid = getattr(self, 'payment_details_id', None)
        if pid is None:
            return None

        # If userId was omitted, try to use the current user id from context
        from utils.Dataloaders import get_user_id, is_verified_user
        if userId is None:
            default_uid = get_user_id(info)
            if default_uid is not None:
                try:
                    userId = uuid.UUID(str(default_uid))
                except Exception:
                    userId = None

        # If caller is not verified, require the (provided or defaulted)
        # userId to be a participant of this event.
        if not is_verified_user(info):
            if userId is not None:
                eu_loader = loaders.eventusers
                rows = await eu_loader.filter_by(event_id=self.id, user_id=userId)
                if not any(True for _ in rows):
                    # user is not a participant => do not expose nested data
                    return None

        row = await loader.load(id=pid)
        if row is None:
            return None

        # Mask sensitive payment fields for non-verified users
        show_all = is_verified_user(info)
        account_number = row.account_number if show_all else None
        bank_code = row.bank_code if show_all else None
        return PaymentDetailsGQL(
            account_number=account_number,
            bank_code=bank_code,
            payout=row.payout,
            sum_amount=row.sum_amount,
            sum_ammount_in_weeks=row.sum_ammount_in_weeks,
            rpp_total=row.rpp_total,
            rpp_social=row.rpp_social,
            rpp_health=row.rpp_health,
        )

    @strawberry.field(description="Work details (camelCase)")
    async def workDetails(self, info: strawberry.types.Info, userId: typing.Optional[uuid.UUID] = None) -> typing.Optional["WorkDetailsGQL"]:
        loaders = getLoadersFromInfo(info)
        loader = loaders.workDetails
        wid = getattr(self, 'work_details_id', None)
        if wid is None:
            return None

        from utils.Dataloaders import get_user_id, is_verified_user
        # If userId omitted, try to use current user id from context
        if userId is None:
            default_uid = get_user_id(info)
            if default_uid is not None:
                try:
                    userId = uuid.UUID(str(default_uid))
                except Exception:
                    userId = None

        # If caller is not verified, require the provided/defaulted userId to participate
        if not is_verified_user(info):
            if userId is not None:
                eu_loader = loaders.eventusers
                rows = await eu_loader.filter_by(event_id=self.id, user_id=userId)
                if not any(True for _ in rows):
                    return None

        row = await loader.load(id=wid)
        if row is None:
            return None

        # Mask sensitive work fields for non-verified users
        show_all = is_verified_user(info)
        monthly_salary = row.monthly_salary if show_all else None
        classified_information = row.classified_information if show_all else None
        confidentiality_level = row.confidentiality_level if show_all else None
        return WorkDetailsGQL(
            hours_per_week=row.hours_per_week,
            range_of_work=row.range_of_work,
            range_of_work_unit=row.range_of_work_unit,
            work_task=row.work_task,
            start_of_work=row.start_of_work,
            monthly_salary=monthly_salary,
            place_of_work=row.place_of_work,
            bonus_per_part=row.bonus_per_part,
            working_hours=row.working_hours,
            range_of_holidays=row.range_of_holidays,
            travel_expenses=row.travel_expenses,
            working_conditions=row.working_conditions,
            classified_information=classified_information,
            confidentiality_level=confidentiality_level,
            author_rules=row.author_rules,
            place_of_handover=row.place_of_handover,
            responsible_person=row.responsible_person,
        )

    @strawberry.field(description="""returns and event""")
    async def event_by_id(info: strawberry.types.Info, id: uuid.UUID) -> typing.Optional["EventGQLModel"]:
        return await EventGQLModel.resolve_reference(info, id)

    ###################################################################
    #
    # Mutations
    #
    ###################################################################

    @strawberry.input(description="definition of event used for creation")
    class EventInsertGQLModel:
        name: str = strawberry.field(description="name / label of event")
        id: typing.Optional[uuid.UUID] = strawberry.field(description="primary key (UUID), could be client generated", default=None)
        masterevent_id: typing.Optional[uuid.UUID] = strawberry.field(description="ID of master event", default=None)
        startdate: typing.Optional[datetime.datetime] = strawberry.field(description="moment when event starts", default_factory=lambda: datetime.datetime.now())
        enddate: typing.Optional[datetime.datetime] = strawberry.field(description="moment when event ends", default_factory=lambda: datetime.datetime.now() + datetime.timedelta(minutes = 30))

    @strawberry.input(description="definition of event used for update")
    class EventUpdateGQLModel:
        id: uuid.UUID = strawberry.field(description="primary key (UUID), identifies object of operation")
        lastchange: datetime.datetime = strawberry.field(description="timestamp / token for multiuser updates")
        name: typing.Optional[str] = strawberry.field(description="name / label of event", default=None)
        masterevent_id: typing.Optional[uuid.UUID] = strawberry.field(description="ID of master event", default=None)
        startdate: typing.Optional[datetime.datetime] = strawberry.field(description="moment when event starts", default=None)
        enddate: typing.Optional[datetime.datetime] = strawberry.field(description="moment when event ends", default=None)


    @strawberry.type(description="result of CUD operation on event")
    class EventResultGQLModel:
        id: typing.Optional[uuid.UUID] = None
        msg: str = strawberry.field(description="result of the operation ok / fail", default="")

        @strawberry.field(description="""returns the event""")
        async def event(self, info: strawberry.types.Info) -> "EventGQLModel":
            return await EventGQLModel.resolve_reference(info, self.id)

    @strawberry.mutation(description="write new event into database")
    async def event_insert(self, info: strawberry.types.Info, event: EventInsertGQLModel) -> "EventGQLModel.EventResultGQLModel":
        loader = getLoadersFromInfo(info).events
        row = await loader.insert(event)
        result = EventGQLModel.EventResultGQLModel()
        result.msg = "ok"
        result.id = row.id
        return result

    @strawberry.mutation(description="update the event in database")
    async def event_update(self, info: strawberry.types.Info, event: EventUpdateGQLModel) -> "EventGQLModel.EventResultGQLModel":
        loader = getLoadersFromInfo(info).events
        row = await loader.update(event)
        result = EventGQLModel.EventResultGQLModel()
        result.id = event.id
        if row is None:
            result.msg = "fail"
        else:    
            result.msg = "ok"
        return result

# Export camelCase query/mutation functions at module level
# These must be defined at module scope, not inside EventGQLModel

@strawberry.field(description="returns an event")
async def eventById(info: strawberry.types.Info, id: uuid.UUID) -> typing.Optional[EventGQLModel]:
    return await EventGQLModel.resolve_reference(info, id)

@strawberry.mutation(description="write new event into database")
async def eventInsert(self, info: strawberry.types.Info, event: "EventGQLModel.EventInsertGQLModel") -> "EventGQLModel.EventResultGQLModel":
    loader = getLoadersFromInfo(info).events
    row = await loader.insert(event)
    result = EventGQLModel.EventResultGQLModel()
    result.msg = "ok"
    result.id = row.id
    return result

@strawberry.mutation(description="update the event in database")
async def eventUpdate(self, info: strawberry.types.Info, event: "EventGQLModel.EventUpdateGQLModel") -> "EventGQLModel.EventResultGQLModel":
    loader = getLoadersFromInfo(info).events
    row = await loader.update(event)
    result = EventGQLModel.EventResultGQLModel()
    result.id = event.id
    if row is None:
        result.msg = "fail"
    else:
        result.msg = "ok"
    return result

@strawberry.type(description="Payment details for an event")
class PaymentDetailsGQL:
    account_number: typing.Optional[str] = None
    bank_code: typing.Optional[str] = None
    payout: typing.Optional[str] = None
    sum_amount: typing.Optional[str] = None
    sum_ammount_in_weeks: typing.Optional[str] = None
    rpp_total: typing.Optional[str] = None
    rpp_social: typing.Optional[str] = None
    rpp_health: typing.Optional[str] = None

@strawberry.type(description="Work details for an event")
class WorkDetailsGQL:
    hours_per_week: typing.Optional[str] = None
    range_of_work: typing.Optional[str] = None
    range_of_work_unit: typing.Optional[str] = None
    work_task: typing.Optional[str] = None
    start_of_work: typing.Optional[datetime.datetime] = None
    monthly_salary: typing.Optional[str] = None
    place_of_work: typing.Optional[str] = None
    bonus_per_part: typing.Optional[str] = None
    working_hours: typing.Optional[str] = None
    range_of_holidays: typing.Optional[str] = None
    travel_expenses: typing.Optional[str] = None
    working_conditions: typing.Optional[str] = None
    classified_information: typing.Optional[str] = None
    confidentiality_level: typing.Optional[str] = None
    author_rules: typing.Optional[str] = None
    place_of_handover: typing.Optional[str] = None
    responsible_person: typing.Optional[str] = None

# paymentDetails and workDetails are defined as methods on EventGQLModel above
