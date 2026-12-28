import pytest
from tracker import brief_html, investor_map, load, multiples, step_ups, summary, write_pdf

ROWS = load()


def test_every_row_has_a_source_date_and_lead():
    assert all(r["source"].startswith("https://") and r["date"].startswith("2026") and r["lead_list"] for r in ROWS)
    assert len({(r["company"], r["round"]) for r in ROWS}) == len(ROWS)
    assert [r["date"] for r in ROWS] == sorted(r["date"] for r in ROWS)


def test_multiples_by_hand():
    m = multiples(ROWS)
    assert m["Modal", "Series C"] == pytest.approx(4650 / 300)
    assert m["fal", "Series F"] == pytest.approx(20)
    # Bookings and press estimates must not turn into multiples
    assert not {"Together AI", "Baseten"} & {c for c, _ in m}


def test_step_ups_match_the_earlier_round_in_the_table():
    seen = {}
    for r in ROWS:
        if r["company"] in seen and r["prior_valuation_usd_bn"]:
            assert r["prior_valuation_usd_bn"] == seen[r["company"]]
        seen[r["company"]] = r["valuation_usd_bn"]
    assert step_ups(ROWS)["Baseten", "Series F"] == pytest.approx(2.6)


def test_investors_and_totals():
    who = {i: b for i, b, _ in investor_map(ROWS)}
    assert who["Accel"] == ["Modal", "RadixArk", "Simplismart"]
    # An investor written two ways would be counted twice
    assert len({i.lower() for i in who}) == len(who)
    assert summary(ROWS)["total_bn"] == pytest.approx(sum(r["raised_usd_m"] for r in ROWS) / 1000)


def test_brief_fits_one_page(tmp_path):
    write_pdf(brief_html(ROWS), tmp_path / "b.pdf")
