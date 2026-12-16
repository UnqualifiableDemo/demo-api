from pydantic import MISSING, BaseModel, ConfigDict, StrictBool

from .domain import Civility, CustomerType


class ClientFields(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    civility: Civility
    lastname: str
    firstname: str
    email: str
    phone: str | None = None
    city: str | None = None
    customerType: CustomerType
    emailNotifications: StrictBool
    smsNotifications: StrictBool


class ClientCreate(ClientFields):
    pass


class ClientReplace(ClientFields):
    pass


class ClientPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    civility: Civility | MISSING = MISSING
    lastname: str | MISSING = MISSING
    firstname: str | MISSING = MISSING
    email: str | MISSING = MISSING
    phone: str | None | MISSING = MISSING
    city: str | None | MISSING = MISSING
    customerType: CustomerType | MISSING = MISSING
    emailNotifications: StrictBool | MISSING = MISSING
    smsNotifications: StrictBool | MISSING = MISSING


class ClientResponse(ClientFields):
    id: str


class Error(BaseModel):
    detail: str
    field: str | None = None
