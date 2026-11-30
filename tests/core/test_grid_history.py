"""Grid power per 30 s for the diagnostics (OPDRACHT-sets-naam-fase §4)."""

from zephyr_core.grid_history import COLUMNS, PHASE_COLUMNS, GridHistory


def test_rows_hold_average_lowest_and_highest() -> None:
    h = GridHistory(lambda: "t")
    for t, w in ((0.0, 100.0), (10.0, 2500.0), (20.0, -100.0)):
        h.add(t, w)
    assert h.view()["rows"] == []  # the row closes with the first report after 30 s
    h.add(31.0, 0.0)
    assert h.view() == {"columns": list(COLUMNS), "rows": [["t", 833, -100, 2500]]}


def test_phase_columns_only_when_known() -> None:
    h = GridHistory(lambda: "t")
    h.add(0.0, 300.0, (100.0, None, 200.0))
    h.add(10.0, 500.0, (300.0, None, 200.0))
    h.add(40.0, 0.0, (None, None, None))
    view = h.view()
    assert view["columns"] == [*COLUMNS, *PHASE_COLUMNS]
    assert view["rows"] == [["t", 400, 300, 500, 200, None, 200]]
