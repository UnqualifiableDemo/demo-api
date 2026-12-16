import pytest


@pytest.fixture
def data():
    return dict(civility="female", lastname=" Martin ", firstname=" Ada ",
                email=" Ada@exemple.fr ", phone=" 01234 ", city=" Paris ",
                customerType="professional", emailNotifications=True,
                smsNotifications=False)
