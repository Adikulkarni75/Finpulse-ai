import pandas as pd

from app.services.risk_service import detect


def make_series(values):
    idx = pd.date_range("2026-01-01", periods=len(values), freq="D")
    return pd.Series(values, index=idx)


def test_clear_spike_is_detected():
    values = [20, 22, 19, 21, 23, 20, 18, 22, 21, 20, 19, 22, 21, 20, 110]
    alerts = detect(make_series(values), "UPI", "Pending Transaction")
    assert len(alerts) == 1
    assert alerts[0]["observed"] == 110


def test_normal_noise_is_not_detected():
    values = [20, 22, 19, 21, 23, 20, 18, 22, 21, 20, 19, 22, 21, 20, 24]
    assert detect(make_series(values), "UPI", "Pending Transaction") == []


def test_tiny_volumes_are_ignored():
    values = [0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 9]
    assert detect(make_series(values), "UPI", "Other") == []


def test_too_little_history_gives_no_alerts():
    assert detect(make_series([5, 6, 5, 90]), "UPI", "Other") == []


def test_drop_in_volume_is_not_an_alert():
    values = [40, 42, 39, 41, 43, 40, 38, 42, 41, 40, 39, 42, 41, 40, 2]
    assert detect(make_series(values), "UPI", "Other") == []