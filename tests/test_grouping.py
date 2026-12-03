"""Field ``group`` keeps zero amounts (they are values, not missing matches)."""

from invoice2data.extract.utils import _apply_grouping


def test_sum_of_zero_amounts_is_zero() -> None:
    assert _apply_grouping({"group": "sum"}, [0.0, 0.0]) == 0.0


def test_min_includes_zero() -> None:
    assert _apply_grouping({"group": "min"}, [12.5, 0.0, 3.0]) == 0.0


def test_first_and_last_keep_zero() -> None:
    assert _apply_grouping({"group": "first"}, [0, 7, 9]) == 0
    assert _apply_grouping({"group": "last"}, [7, 9, 0]) == 0


def test_missing_values_are_still_dropped() -> None:
    assert _apply_grouping({"group": "first"}, [None, "", "A-1"]) == "A-1"
    assert _apply_grouping({"group": "sum"}, [None, 2.5, 1.5]) == 4.0
