"""Contrat HTTP français. Le service et le stockage restent communs à la v1."""

from dataclasses import asdict
from enum import StrEnum
from typing import Annotated

from pydantic import MISSING, BaseModel, ConfigDict, Field, StrictBool

from .domain import (
    EMAIL_PATTERN,
    WHITESPACE,
    Civility,
    Client,
    CustomerType,
    InvalidField,
    trim,
)

# Décrire les contraintes sans déplacer les erreurs métier vers Pydantic.
ESPACES = "".join(rf"\u{ord(c):04x}" for c in WHITESPACE)
Nom = Annotated[
    str,
    Field(
        description="Au moins deux caractères après retrait des espaces en début et fin.",
        json_schema_extra={
            "minLength": 2,
            "pattern": rf"[^{ESPACES}][\s\S]*[^{ESPACES}]",
        },
    ),
]
# Le dépôt partagé peut contenir des noms d'un caractère saisis via la v1.
NomEnregistre = Annotated[
    str, Field(json_schema_extra={"pattern": f"[^{ESPACES}]", "minLength": 1})
]
Mail = Annotated[
    str,
    Field(json_schema_extra={"pattern": rf"^[{ESPACES}]*{EMAIL_PATTERN}[{ESPACES}]*$"}),
]

CHAMPS = {
    "civilite": "civility",
    "nom": "lastname",
    "prenom": "firstname",
    "mail": "email",
    "telephone": "phone",
    "ville": "city",
    "typeClient": "customer_type",
    "notificationsMail": "email_notifications",
    "notificationsSms": "sms_notifications",
}
NOMS = {v: k for k, v in CHAMPS.items()}


class Civilite(StrEnum):
    monsieur = "monsieur"
    madame = "madame"


class TypeClient(StrEnum):
    particulier = "particulier"
    professionnel = "professionnel"
    association = "association"


CIVILITES = {Civilite.monsieur: Civility.male, Civilite.madame: Civility.female}
TYPES = {
    TypeClient.particulier: CustomerType.individual,
    TypeClient.professionnel: CustomerType.professional,
    TypeClient.association: CustomerType.association,
}

CIVILITES_FR = {v: k for k, v in CIVILITES.items()}
TYPES_FR = {v: k for k, v in TYPES.items()}

EXEMPLE = {
    "civilite": "madame",
    "nom": "Aumaly",
    "prenom": "Anne",
    "mail": "anne@example.org",
    "telephone": "0612345678",
    "ville": "Paris",
    "typeClient": "professionnel",
    "notificationsMail": True,
    "notificationsSms": False,
}


class Donnees(BaseModel):
    model_config = ConfigDict(extra="forbid")

    def pour_service(self) -> dict:
        valeurs = self.model_dump()
        for champ, libelle in (("nom", "nom"), ("prenom", "prénom")):
            if champ in valeurs:
                valeur = trim(valeurs[champ])
                if valeur and len(valeur) < 2:
                    raise InvalidField(
                        CHAMPS[champ],
                        f"Le {libelle} doit contenir au moins 2 caractères.",
                    )
        if "civilite" in valeurs:
            valeurs["civilite"] = CIVILITES[valeurs["civilite"]]
        if "typeClient" in valeurs:
            valeurs["typeClient"] = TYPES[valeurs["typeClient"]]
        return {CHAMPS[k]: v for k, v in valeurs.items()}


class FicheClient(Donnees):
    model_config = ConfigDict(json_schema_extra={"examples": [EXEMPLE]})
    civilite: Civilite
    nom: Nom
    prenom: Nom
    mail: Mail
    telephone: str | None = None
    ville: str | None = None
    typeClient: TypeClient
    notificationsMail: StrictBool
    notificationsSms: StrictBool


class Modification(Donnees):
    model_config = ConfigDict(json_schema_extra={"examples": [{"ville": "Lyon"}]})
    civilite: Civilite | MISSING = MISSING
    nom: Nom | MISSING = MISSING
    prenom: Nom | MISSING = MISSING
    mail: Mail | MISSING = MISSING
    telephone: str | None | MISSING = MISSING
    ville: str | None | MISSING = MISSING
    typeClient: TypeClient | MISSING = MISSING
    notificationsMail: StrictBool | MISSING = MISSING
    notificationsSms: StrictBool | MISSING = MISSING


class ClientEnregistre(FicheClient):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [EXEMPLE | {"id": "ef1e9657-d578-48ee-87d7-ae345cda2157"}]
        }
    )
    id: str
    nom: NomEnregistre
    prenom: NomEnregistre
    telephone: str | None
    ville: str | None

    @classmethod
    def depuis(cls, client: Client):
        data = asdict(client)
        data["civility"] = CIVILITES_FR[client.civility]
        data["customer_type"] = TYPES_FR[client.customer_type]
        return cls(**{NOMS.get(k, k): v for k, v in data.items()})


class Erreur(BaseModel):
    code: str
    detail: str
    champ: str | None = None
