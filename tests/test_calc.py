import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bpm-estimate", "scripts"))
import bpm_quote as q  # noqa: E402


class CalcTest(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual(q.half_up(6.5), 7)
        self.assertEqual(q.half_up(6.4), 6)
        self.assertEqual(q.half_up(2.5), 3)  # 은행가 반올림이 아님
        self.assertEqual(q.trunc_10k(123_456_789), 123_450_000)

    def test_mm(self):
        c = q.load_config()
        b = q.calc_build(c, 1, 100, 10, 10)
        self.assertEqual(b["ha"], 1500)
        self.assertEqual(b["sa"], 300)
        self.assertAlmostEqual(b["total_md"], 510)
        self.assertEqual([r["mm_int"] for r in b["roles"]], [7, 10, 7])
        self.assertEqual([round(r["md"], 6) for r in b["roles"]], [147, 210, 153])

    def test_summary_consistency(self):
        s = q.main(["--dry-run", "--json", "--company", "테스트", "--level", "금융",
                    "--processes", "100", "--links", "10", "--activities", "10",
                    "--prod-cores", "8", "--prod-dc", "50", "--dr-cores", "8", "--dr-dc", "70",
                    "--maint-rate", "15", "--date", "2026-01-02"])
        self.assertEqual(s["supply_total_won"],
                         s["prod_dc_price_won"] + s["dr_dc_price_won"] + s["build_dc_price_won"])
        self.assertEqual(s["quote_total_vat_won"], round(s["supply_total_won"] * 1.1))
        self.assertEqual(s["maint_won"],
                         q.trunc_10k((s["prod_dc_price_won"] + s["dr_dc_price_won"]) * 0.15))
        for v in (s["supply_total_won"], s["maint_won"]):
            self.assertEqual(v % 10000, 0)


if __name__ == "__main__":
    unittest.main()
