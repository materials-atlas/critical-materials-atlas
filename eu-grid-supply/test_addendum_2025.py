"""Tests for the dated 2025 addendum. Run from the repository root: python -m pytest eu-grid-supply -q"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_paper as b  # noqa: E402

RESULTS = b.evaluate()
ADDENDUM = b.evaluate_addendum()


def test_filed_paper_renders_as_filed():
    assert hashlib.sha256(b.render(RESULTS).encode("utf-8")).hexdigest() == b.FILED_RENDER_SHA256


def test_addendum_removes_cleanly():
    page = b.build_page(RESULTS, ADDENDUM)
    assert b.strip_blocks(page) == b.render(RESULTS)
    assert page.count(b.OPEN) == 5 and page.count(b.CLOSE) == 5
    assert "Correction, 13 December 2026" in page and page.count("Correction, 13 December 2026") == 2


def test_published_page_is_the_filed_page_plus_the_addendum():
    """The page on disk may carry the site's head post-pass (favicons on the charset line); nothing else differs."""
    on_disk = (b.ROOT / "grid-exposure.html").read_text(encoding="utf-8")
    filed = b.render(RESULTS)
    stripped = b.strip_blocks(on_disk).split("\n")
    expected = filed.split("\n")
    assert len(stripped) == len(expected)
    differ = [i for i, (x, y) in enumerate(zip(stripped, expected)) if x != y]
    assert differ in ([], [3]) and stripped[3].startswith(expected[3])


def test_filed_method_gives_filed_2024_and_six_2025_shares():
    comps = ADDENDUM["components"]
    assert ADDENDUM["formed"] == sorted(k for k in comps if k != "inverters")
    assert round(comps["transformers"]["year_2025"]["china_share_of_supply"], 3) == 0.113
    assert comps["transformers"]["filed_2024"]["china_share_of_supply"] == 0.0913


def test_inverters_not_repaired():
    inv = ADDENDUM["components"]["inverters"]["year_2025"]
    assert inv["production_missing_codes"] == ["27904155"]
    assert inv["china_share_of_supply"] is None and inv["china_share_of_supply_upper_bound"] is None
    assert inv["production_meur"] == 0


def test_member_states_add_up():
    for y in ("2024", "2025"):
        total = sum(r[y]["from_china_meur"] for r in ADDENDUM["member_states_above_10mva"])
        assert abs(total - ADDENDUM["eu_above_10mva"][y]["from_china_meur"]) < 0.5
