import pytest

from capacity_planner.forecaster import CapacityForecaster, InsufficientDataError

DAY = 86400.0


def test_perfect_linear_growth_is_forecast_exactly():
    forecaster = CapacityForecaster()
    forecaster.add_sample(timestamp=0, usage=10)
    forecaster.add_sample(timestamp=DAY, usage=20)
    forecaster.add_sample(timestamp=2 * DAY, usage=30)

    assert forecaster.forecast_usage_at(3 * DAY) == pytest.approx(40.0)


def test_growth_rate_per_day_matches_slope_of_perfect_line():
    forecaster = CapacityForecaster()
    forecaster.add_sample(timestamp=0, usage=10)
    forecaster.add_sample(timestamp=DAY, usage=20)
    assert forecaster.growth_rate_per_day() == pytest.approx(10.0)


def test_days_until_threshold_with_perfect_linear_growth():
    forecaster = CapacityForecaster()
    forecaster.add_sample(timestamp=0, usage=0)
    forecaster.add_sample(timestamp=DAY, usage=10)  # cresce 10/dia

    # atualmente em 10 (no ultimo timestamp), limite 50 -> faltam 40 unidades a 10/dia = 4 dias
    days = forecaster.days_until_threshold(threshold=50)
    assert days == pytest.approx(4.0)


def test_days_until_threshold_returns_zero_if_already_past_threshold():
    forecaster = CapacityForecaster()
    forecaster.add_sample(timestamp=0, usage=0)
    forecaster.add_sample(timestamp=DAY, usage=100)

    days = forecaster.days_until_threshold(threshold=50)
    assert days == 0.0


def test_days_until_threshold_returns_none_for_flat_usage():
    forecaster = CapacityForecaster()
    forecaster.add_sample(timestamp=0, usage=50)
    forecaster.add_sample(timestamp=DAY, usage=50)

    assert forecaster.days_until_threshold(threshold=100) is None


def test_days_until_threshold_returns_none_for_declining_usage():
    forecaster = CapacityForecaster()
    forecaster.add_sample(timestamp=0, usage=100)
    forecaster.add_sample(timestamp=DAY, usage=80)

    assert forecaster.days_until_threshold(threshold=200) is None


def test_noisy_samples_still_fit_the_underlying_linear_trend_reasonably():
    forecaster = CapacityForecaster()
    # tendencia real: usage = 10 * dia, com pequeno ruido
    forecaster.add_sample(timestamp=0 * DAY, usage=1)
    forecaster.add_sample(timestamp=1 * DAY, usage=9)
    forecaster.add_sample(timestamp=2 * DAY, usage=21)
    forecaster.add_sample(timestamp=3 * DAY, usage=29)
    forecaster.add_sample(timestamp=4 * DAY, usage=41)

    growth_rate = forecaster.growth_rate_per_day()
    assert growth_rate == pytest.approx(10.0, abs=1.0)


def test_insufficient_data_raises_with_fewer_than_two_samples():
    forecaster = CapacityForecaster()
    with pytest.raises(InsufficientDataError):
        forecaster.forecast_usage_at(timestamp=100)

    forecaster.add_sample(timestamp=0, usage=10)
    with pytest.raises(InsufficientDataError):
        forecaster.forecast_usage_at(timestamp=100)


def test_all_samples_at_same_timestamp_raises():
    forecaster = CapacityForecaster()
    forecaster.add_sample(timestamp=100, usage=10)
    forecaster.add_sample(timestamp=100, usage=20)
    with pytest.raises(InsufficientDataError):
        forecaster.growth_rate_per_day()


def test_sample_count_tracks_number_of_samples_added():
    forecaster = CapacityForecaster()
    forecaster.add_sample(timestamp=0, usage=1)
    forecaster.add_sample(timestamp=1, usage=2)
    assert forecaster.sample_count() == 2


def test_days_until_threshold_uses_most_recent_sample_by_default():
    forecaster = CapacityForecaster()
    forecaster.add_sample(timestamp=0, usage=0)
    forecaster.add_sample(timestamp=DAY, usage=10)
    forecaster.add_sample(timestamp=2 * DAY, usage=20)

    # usando o timestamp mais recente (2*DAY, usage=20) como ponto de partida
    days = forecaster.days_until_threshold(threshold=60)
    assert days == pytest.approx(4.0)
