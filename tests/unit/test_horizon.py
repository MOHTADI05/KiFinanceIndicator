from app.services.horizon import horizon_for_timeframe


def test_horizon_defaults() -> None:
    assert horizon_for_timeframe("1h") == 6
    assert horizon_for_timeframe("4h") == 4


def test_horizon_unknown() -> None:
    try:
        horizon_for_timeframe("3h")
        assert False, "expected ValueError"
    except ValueError:
        pass
