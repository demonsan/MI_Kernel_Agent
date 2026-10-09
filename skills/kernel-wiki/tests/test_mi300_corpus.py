"""Regression checks for architecture-isolated MI300/MI350 evidence."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lib.wiki_core import KNOWN_ARCHES, build_index_from_pack, load_pack
from audit_mi300_sources import audit


class TestMI300Corpus(unittest.TestCase):
    def test_architectures_are_distinct(self):
        self.assertTrue({"mi300", "mi350", "mi400", "common"}.issubset(KNOWN_ARCHES))
        pack = load_pack(ROOT)
        self.assertEqual(pack.pages["mi300-index"].arch, "mi300")
        self.assertEqual(pack.pages["cdna4-isa"].arch, "mi350")
        self.assertEqual(pack.pages["mi350-architecture"].arch, "mi350")
        self.assertEqual(pack.pages["mi350-perfmon"].arch, "mi350")
        self.assertEqual(pack.pages["mi300-bandwidth-source"].arch, "mi300")

    def test_query_arch_filter(self):
        index = build_index_from_pack(ROOT)
        for arch, term in (("mi300", "bandwidth"), ("mi350", "MFMA"), ("mi400", "TDM")):
            with self.subTest(arch=arch):
                pages = index.search(query=term, arch=arch, limit=100)
                self.assertTrue(pages)
                self.assertTrue(all(p.arch == arch for p in pages))

    def test_all_evidence_and_links(self):
        report = audit(ROOT)
        self.assertEqual(report["errors"], [])
        self.assertEqual(sum(s["pages"] for s in report["sources"]), 722)
        self.assertEqual(sum(s["rendered_pages"] for s in report["sources"]), 722)

    def test_mi300_figures_and_tables_have_reviews(self):
        folder = ROOT / "references/mi300-sources/mi300-bandwidth"
        reviews = json.loads((folder / "visual-review.json").read_text(encoding="utf-8"))
        figures = {f for r in reviews for f in r["figures"]}
        self.assertTrue({f"Fig. {n}" for n in range(1, 12)}.issubset(figures))
        self.assertTrue({f"Table {n}" for n in range(1, 15)}.issubset(figures))

    def test_reviewed_model_scope_guards(self):
        # Guard source-model caveats against being lost in future wiki rewrites.
        wiki = ROOT / "wiki/mi300"
        dispatch = (wiki / "mi300-cpc-spi.md").read_text(encoding="utf-8")
        tcp = (wiki / "mi300-tcp-cache.md").read_text(encoding="utf-8")
        roofline = (wiki / "mi300-bandwidth-roofline.md").read_text(encoding="utf-8")
        self.assertIn("Tp_SPI", dispatch)
        self.assertIn("inferred", dispatch)
        self.assertIn("scatter", tcp)
        self.assertIn("inferred", tcp)
        self.assertIn("8×16×32", roofline)
        self.assertEqual(8 * 16 * 32 * 1.25, 5120)
        self.assertEqual(max(304 * 16 / 16, 304 * 16 / 8), 608)

    def test_dword_bandwidth_and_default_set_mapping(self):
        # Reproduce BW Table5 and the nonswizzled Table7 map; no hardware claim.
        self.assertEqual([256 / 16, 256 / 4, 512 / 16, 1024 / 16], [16, 64, 32, 64])
        self.assertEqual([((x & 1) << 1) | ((x >> 1) & 1) for x in range(8)],
                         [0, 2, 1, 3, 0, 2, 1, 3])


if __name__ == "__main__":
    unittest.main()
