"""Fast method checks, independent of the raw snapshots. Run in the project environment."""
import numpy as np
import pytest

from analyze import partial, past, select, sales_test


def test_partial_window_excludes_both_endpoints():
    assert partial(np.array([0,1,7,15,16])).tolist() == [0,1,7,15,0]


def test_future_changes_cannot_enter_a_forecast():
    panel = {"flags": np.zeros((2,42)), "sales": np.ones((2,42)), "discount": np.ones((2,42))}
    scores, features, predictions, fallback = past(panel, 28)
    reference = [np.column_stack(list(d.values())).copy() for d in (scores, features, predictions)]
    panel["flags"][:, 28:] = 15
    panel["sales"][:, 28:] = 700
    panel["discount"][:, 28:] = .01
    revised = past(panel, 28)
    assert revised[-1] == fallback
    for expected, values in zip(reference, revised[:3]):
        np.testing.assert_array_equal(expected, np.column_stack(list(values.values())))


def test_matching_weekdays_and_fallback():
    flags = np.zeros((1,28))
    flags[:, ::7] = 1
    flags[:, 1:15:7] = 16
    scores, _, forecasts, fallback = past(
        {"flags": flags, "sales": np.arange(28,dtype=float)[None,:], "discount":np.ones_like(flags)}, 28)
    assert fallback == 1
    assert forecasts["clear4"][0,0] == forecasts["mean4"][0,0] == 10.5
    assert forecasts["clear4"][0,1] == (15+22)/2
    assert forecasts["last"][0].tolist() == list(range(21,28))
    assert scores["partial28"][0] == 1 and scores["partial7"][0] == 1


def test_quota_and_ties_are_deterministic():
    score = np.array([1,2,2,4,5,6])
    stores = np.array([0,0,0,1,1,1])
    tie = np.array([0,2,1,3,4,5])
    assert np.flatnonzero(select(score, 2, tie)).tolist() == [4,5]
    assert np.flatnonzero(select(score, 2, tie, stores)).tolist() == [2,5]
    # One spare slot with equal remainders goes to the lower store ID.
    assert np.flatnonzero(select(score, 3, tie, stores)).tolist() == [1,2,5]


def test_zero_sales_and_signed_bias():
    actual = np.array([[0., 2.], [0., 8.]])
    forecast = np.array([[0., 1.], [0., 9.]])
    scores = sales_test(actual, np.array([[16,0],[16,3]]), {"mean4":forecast, "clear4":forecast}, {})
    assert scores["full"]["scores"]["mean4"]["wape"] is None
    assert scores["all"]["scores"]["mean4"]["wape"] == pytest.approx(20)
    assert scores["all"]["scores"]["mean4"]["bias"] == 0
