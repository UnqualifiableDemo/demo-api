import pytest


@pytest.fixture
def data():
    return {
        "civility": "female",
        "lastname": " Martin ",
        "firstname": " Ada ",
        "email": " Ada@exemple.fr ",
        "phone": " 01234 ",
        "city": " Paris ",
        "customerType": "professional",
        "emailNotifications": True,
        "smsNotifications": False,
    }
