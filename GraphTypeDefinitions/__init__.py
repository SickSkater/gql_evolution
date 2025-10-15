import strawberry
from .eventGQLModel import eventById, eventInsert, eventUpdate

@strawberry.type(description="Type for query root")
class Query:
    @strawberry.field(
        description="""Returns hello world"""
        )
    async def hello(
        self,
        info: strawberry.types.Info,
    ) -> str:
        return "hello world"

    eventById = eventById

@strawberry.type(description="Type for mutation root")
class Mutation:
    eventInsert = eventInsert
    eventUpdate = eventUpdate

schema = strawberry.federation.Schema(
    query=Query,
    mutation=Mutation
)