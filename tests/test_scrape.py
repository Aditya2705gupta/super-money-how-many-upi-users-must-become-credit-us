"""The news-prose parser credits each figure to the right app and month."""
from scraper.scrape import parse


def test_parse_attributes_figures():
    text = ("Navi processed 1.36 billion transactions, up 6.5% from 1.27 billion in October. "
            "Its volume rose 123.7% from 606.61 million in November 2025. "
            "super.money processed 403.96 million transactions worth ₹21,192 Cr, down 3.5% from 418.74 million in October. "
            "WhatsApp was the only other app to grow. It processed 216.45 million transactions.")
    got = {(r["app"], r["month"]): (r["txn_mn"], r["value_cr"]) for r in parse(text, "2026-11", "u")}
    assert got == {
        ("Navi", "2026-11"): (1360.0, ""), ("Navi", "2026-10"): (1270.0, ""), ("Navi", "2025-11"): (606.61, ""),
        ("super.money", "2026-11"): (403.96, 21192.0), ("super.money", "2026-10"): (418.74, ""),
        ("WhatsApp", "2026-11"): (216.45, ""),
    }
