"""The second check, which the author of the code never sees: https://nssdc.gsfc.nasa.gov/planetary/factsheet/jupiterfact.html"""

from orbit import period_days


def test_jupiter():
    assert abs(period_days(5.20336) - 4332.589) < 5
