from pydantic import MISSING, BaseModel, ConfigDict, StrictBool
from pydantic.alias_generators import to_camel

from .domain import Civility, CustomerType

EXAMPLE = {
    "civility": "female",
    "lastname": "Aumaly",
    "firstname": "Anne",
    "email": "anne@example.org",
    "phone": "0123456789",
    "city": "Paris",
    "customerType": "individual",
    "emailNotifications": True,
    "smsNotifications": False,
}


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", alias_generator=to_camel)


class ClientFields(Payload):
    model_config = ConfigDict(json_schema_extra={"examples": [EXAMPLE]})

    civility: Civility
    lastname: str
    firstname: str
    email: str
    phone: str | None = None
    city: str | None = None
    customer_type: CustomerType
    email_notifications: StrictBool
    sms_notifications: StrictBool


class ClientCreate(ClientFields):
    pass


class ClientReplace(ClientFields):
    pass


class ClientPatch(Payload):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"city": None, "smsNotifications": True}]}
    )

    civility: Civility | MISSING = MISSING
    lastname: str | MISSING = MISSING
    firstname: str | MISSING = MISSING
    email: str | MISSING = MISSING
    phone: str | None | MISSING = MISSING
    city: str | None | MISSING = MISSING
    customer_type: CustomerType | MISSING = MISSING
    email_notifications: StrictBool | MISSING = MISSING
    sms_notifications: StrictBool | MISSING = MISSING


class ClientResponse(ClientFields):
    model_config = ConfigDict(
        from_attributes=True,
        validate_by_name=True,
        json_schema_extra={
            "examples": [EXAMPLE | {"id": "ef1e9657-d578-48ee-87d7-ae345cda2157"}]
        },
    )
    id: str
    phone: str | None
    city: str | None


class Error(BaseModel):
    code: str
    detail: str
    field: str | None = None
