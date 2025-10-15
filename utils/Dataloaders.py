import logging
import datetime
import typing
from sqlalchemy import select
from functools import cache
import enum

from DBDefinitions import EventModel, EventUserModel, EventPaymentDetails, EventWorkDetails

def update(destination, source=None, extraValues={}):
    """Updates destination's attributes with source's attributes.
    Attributes with value None are not updated."""
    if source is not None:
        for name in dir(source):
            if name.startswith("_"):
                continue
            value = getattr(source, name)
            if value is not None:
                setattr(destination, name, value)

    for name, value in extraValues.items():
        setattr(destination, name, value)

    return destination


def createLoader(asyncSessionMaker, DBModel):
    baseStatement = select(DBModel)
    class Loader:
        async def load(self, id):
            async with asyncSessionMaker() as session:
                statement = baseStatement.filter_by(id=id)
                rows = await session.execute(statement)
                rows = rows.scalars()
                row = next(rows, None)
                return row
        
        async def filter_by(self, **kwargs):
            async with asyncSessionMaker() as session:
                statement = baseStatement.filter_by(**kwargs)
                rows = await session.execute(statement)
                rows = rows.scalars()
                return rows

        async def insert(self, entity, extra={}):
            newdbrow = DBModel()
            newdbrow = update(newdbrow, entity, extra)
            async with asyncSessionMaker() as session:
                session.add(newdbrow)
                await session.commit()
            return newdbrow
            
        async def update(self, entity, extraValues={}):
            async with asyncSessionMaker() as session:
                statement = baseStatement.filter_by(id=entity.id)
                rows = await session.execute(statement)
                rows = rows.scalars()
                rowToUpdate = next(rows, None)

                result = None
                if rowToUpdate is not None:
                    dochecks = hasattr(rowToUpdate, 'lastchange')             
                    checkpassed = True  
                    if (dochecks):
                        if (entity.lastchange != rowToUpdate.lastchange):
                            result = None
                            checkpassed = False                        
                        else:
                            entity.lastchange = datetime.datetime.now()
                    if checkpassed:
                        rowToUpdate = update(rowToUpdate, entity, extraValues=extraValues)
                        await session.commit()
                        result = rowToUpdate               
            return result


    return Loader()

def createLoaders(asyncSessionMaker):
    class Loaders:
        @property
        @cache
        def events(self):
            return createLoader(asyncSessionMaker, EventModel)

        @property
        @cache
        def eventusers(self):
            return createLoader(asyncSessionMaker, EventUserModel)

        @property
        @cache
        def paymentDetails(self):
            return createLoader(asyncSessionMaker, EventPaymentDetails)

        @property
        @cache
        def workDetails(self):
            return createLoader(asyncSessionMaker, EventWorkDetails)
        
    return Loaders()


def createLoadersContext(asyncSessionMaker):
    return {
        "loaders": createLoaders(asyncSessionMaker)
    }

def getLoadersFromInfo(info):
    context = info.context
    loaders = context["loaders"]
    return loaders


demouser = {
    "id": "2d9dc5ca-a4a2-11ed-b9df-0242ac120003",
    "name": "John",
    "surname": "Newbie",
    "email": "john.newbie@world.com",
    "roles": [
        {
            "valid": True,
            "group": {
                "id": "2d9dcd22-a4a2-11ed-b9df-0242ac120003",
                "name": "Uni"
            },
            "roletype": {
                "id": "ced46aa4-3217-4fc1-b79d-f6be7d21c6b6",
                "name": "administrátor"
            }
        },
        {
            "valid": True,
            "group": {
                "id": "2d9dcd22-a4a2-11ed-b9df-0242ac120003",
                "name": "Uni"
            },
            "roletype": {
                "id": "ae3f0d74-6159-11ed-b753-0242ac120003",
                "name": "rektor"
            }
        }
    ]
}

def getUserFromInfo(info):
    context = info.context
    #print(list(context.keys()))
    result = context.get("user", None)
    if result is None:
        authorization = context["request"].headers.get("Authorization", None)
        if authorization is not None:
            if 'Bearer ' in authorization:
                token = authorization.split(' ')[1]
                # Demo tokens: map to demo users for testing
                if token == "2d9dc5ca-a4a2-11ed-b9df-0242ac120003":
                    # regular demo user
                    result = demouser
                    context["user"] = result
                if token == "verified-1111-2222-3333-444444444444":
                    # Demo verified token mapping 
                    demoverified = {
                        **demouser,
                        "id": "11111111-1757-4c5b-8626-f745bf6ae079",
                        "name": "Verena",
                        "surname": "Verified",
                        "roles": [
                            {
                                "valid": True,
                                "group": {"id": "grp-verified", "name": "VerifiedGroup"},
                                "roletype": {"id": "role-verified", "name": "verified_user"}
                            }
                        ]
                    }
                    result = demoverified
                    context["user"] = result
    logging.debug("getUserFromInfo", result)
    return result


def is_verified_user(info) -> bool:
    """Return True if the current request user is considered a verified user.

    For demo purposes this checks the roles array for a roletype named 'verified_user'.
    """
    user = getUserFromInfo(info)
    if not user:
        return False
    roles = user.get("roles", [])
    for r in roles:
        rt = r.get("roletype")
        if rt and rt.get("name") == "verified_user":
            return True
    return False


class UserRole(enum.Enum):
    ORDINARY = "ordinary"
    VERIFIED = "verified"


def get_user_id(info) -> typing.Optional[str]:
    """Return user id from context if available (demo tokens populate it)."""
    user = getUserFromInfo(info)
    if not user:
        return None
    return user.get("id")


def get_user_role(info) -> UserRole:
    """Return UserRole.VERIFIED or UserRole.ORDINARY."""
    if is_verified_user(info):
        return UserRole.VERIFIED
    return UserRole.ORDINARY
