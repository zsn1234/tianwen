"""观星几何：距日角距等。"""

import math

from solar_system.observe import elongation_deg, elongation_geocentric


def test_elongation_quadrature():
    earth = (1.0, 0.0, 0.0)
    body = (1.0, 1.0, 0.0)
    elong = elongation_deg(body, earth)
    assert 85 < elong < 95


def test_elongation_geocentric_opposition():
    body = (1.0, 0.0, 0.0)
    sun = (-1.0, 0.0, 0.0)
    elong = elongation_geocentric(body, sun)
    assert abs(elong - 180.0) < 1.0


def test_elongation_geocentric_conjunction():
    body = (1.0, 0.0, 0.0)
    sun = (1.0, 0.0, 0.0)
    elong = elongation_geocentric(body, sun)
    assert elong < 1.0 or math.isclose(elong, 0.0, abs_tol=1.0)
