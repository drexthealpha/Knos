"""The test you choose before the AI starts. Its answer is NASA's: https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html"""

from orbit import period_days


def test_mars():
    assert abs(period_days(1.52366) - 686.980) < 1
