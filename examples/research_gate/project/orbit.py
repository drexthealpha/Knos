def period_days(distance):
    """How long a planet takes around the Sun. `distance` is its mean distance in Earth's distances (Kepler's third law)."""
    return 365.25 * distance**1.5
