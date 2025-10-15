import logging
import typing
import strawberry
from strawberry.permission import BasePermission
from strawberry.types import Info

from utils.Dataloaders import getUserFromInfo, is_verified_user

class SensitiveInfo(BasePermission):
    message = "User is not allowed to read sensitive info"

    async def has_permission(self, source: typing.Any, info: Info, **kwargs) -> bool:
    # Allow access only for demo 'verified_user' role. Replace with
    # real RBAC checks in production.
        user = getUserFromInfo(info)
        result = is_verified_user(info)
        logging.info(f"{user} attempt to get sensitive information -> allowed={result}")
        return result