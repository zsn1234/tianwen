from solar_system.observing_skills import SKILL_SECTIONS, skills_for_bortle


def test_skill_sections_nonempty():
    assert len(SKILL_SECTIONS) >= 4
    for lines in SKILL_SECTIONS.values():
        assert len(lines) >= 2


def test_skills_for_bortle_bounds():
    dark = skills_for_bortle(2)
    bright = skills_for_bortle(8)
    assert len(dark) >= 2
    assert any("深空" in t or "摄影" in t for t in dark)
    assert any("行星" in t or "月球" in t for t in bright)
