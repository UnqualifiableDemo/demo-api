import re
from dataclasses import dataclass
from enum import StrEnum


class Civility(StrEnum):
    male = "male"
    female = "female"


class CustomerType(StrEnum):
    individual = "individual"
    professional = "professional"
    association = "association"


class InvalidField(Exception):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field


class DuplicateEmail(Exception):
    def __init__(self):
        super().__init__("Cette adresse e-mail est déjà utilisée.")


class ClientNotFound(Exception):
    def __init__(self):
        super().__init__("Client introuvable.")


_ATOM = r"[a-zA-Z0-9!#$%&'*+/=?^_`{|}~-]+"
_LABEL = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?"
EMAIL_PATTERN = rf"{_ATOM}(?:\.{_ATOM})*@(?:{_LABEL}\.)+{_LABEL}"
_EMAIL = re.compile(EMAIL_PATTERN)


# Unicode White_Space et BOM, comme String.trim de Dart.
WHITESPACE = "\t\n\v\f\r \x85\xa0\u1680\u2028\u2029\u202f\u205f\u3000\ufeff"
WHITESPACE += "".join(map(chr, range(0x2000, 0x200B)))


def trim(value: str) -> str:
    return value.strip(WHITESPACE)


def email_key(value: str) -> str:
    return trim(value).lower()


@dataclass(frozen=True, kw_only=True)
class Client:
    id: str
    civility: Civility
    lastname: str
    firstname: str
    email: str
    customer_type: CustomerType
    email_notifications: bool
    sms_notifications: bool
    phone: str | None = None
    city: str | None = None

    def __post_init__(self):
        for field, message in (
            ("lastname", "Le nom est obligatoire."),
            ("firstname", "Le prénom est obligatoire."),
            ("email", "L’adresse e-mail est obligatoire."),
        ):
            value = trim(getattr(self, field))
            if not value:
                raise InvalidField(field, message)
            object.__setattr__(self, field, value)
        if not _EMAIL.fullmatch(self.email):
            raise InvalidField("email", "Adresse e-mail invalide.")
        for field in ("phone", "city"):
            object.__setattr__(self, field, trim(getattr(self, field) or "") or None)
