from solar_system.stargazing import StargazingScore, score_from_dict


def test_score_from_dict_roundtrip():
    s = StargazingScore(
        total=62.0,
        deep_sky=40.0,
        planetary=80.0,
        grade_zh="一般",
        deep_sky_grade="较差",
        planetary_grade="良好",
        moon_penalty=30.0,
        twilight_penalty=0.0,
        planet_bonus=24.0,
        light_pollution_penalty=18.0,
        bortle=4,
        visible_planets=["火星"],
        notes=["测试"],
    )
    row = s.to_dict()
    row["notes"] = s.notes
    s2 = score_from_dict(row)
    assert s2.total == 62.0
    assert s2.notes == ["测试"]
