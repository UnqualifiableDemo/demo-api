import pytest


@pytest.fixture
def data():
    return {
        "civility": "female",
        "lastname": " Aumaly ",
        "firstname": " Anne ",
        "email": " Anne@exemple.fr ",
        "phone": " 01234 ",
        "city": " Paris ",
        "customerType": "professional",
        "emailNotifications": True,
        "smsNotifications": False,
    }
