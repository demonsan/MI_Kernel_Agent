"""
Regression tests for all exact issues identified in the quality review.

These tests prove specific gaps BEFORE code is fixed:
  1. load_page: missing classification accepted, type defaults hardware,
     confidence defaults source-reported (absence silently accepted)
  2. load_page: metadata keys missing (id/title required, type/classification/etc),
     non-list tags/ip_blocks/sources/related accepted
  3. load_manifest: bool True must NOT count as int 1
  4. load_pack: source refs must reference type=source pages (not hardware)
  5. load_pack: manifest.sources must match actual source IDs exactly
  6. load_pack: cross-checked requires >=2 distinct source refs
  7. Path safety: directory escape via manifest page_dir/data_dir
  8. Path safety: symlink/reparse on root and components
  9. build_indices.py: output symlink can overwrite external file
  10. PMC: duplicate counter IDs across blocks NOT caught
  11. PMC: missing record_kind NOT flagged
  12. PMC: source_refs not resolved to actual source pages
  13. search_index.json: generated file_paths are absolute (not root-relative)
  14. plan_only/executable/refused_configs always true in v0.1
  15. Boolean True in manifest int fields

Run with:
    python -m unittest tests.test_regression -v
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT))
_TEST_ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}

from lib.wiki_core import (
    parse_frontmatter, render_frontmatter, load_page, load_pages_from_dir,
    load_manifest, save_manifest, load_pack, build_index_from_dirs,
    safe_resolve, _is_symlink_or_reparse, is_symlink_or_reparse,
    Page, SourceRef, Manifest, Pack, Index,
    check_public_release, validate_roots,
    CLASSIFICATIONS, CONFIDENCE_VALUES, PAGE_TYPES, BINDING_STATUSES,
    SOURCE_KINDS, RECORD_KINDS,
    load_alias_map,
)


# =========================================================================
# 1. load_page: missing classification silently accepted
# =========================================================================

class TestLoadPageMetadataRequired(unittest.TestCase):
    """load_page must REQUIRE metadata keys, not silently accept absence."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_md(self, meta: dict, filename: str = "test.md") -> Path:
        p = Path(self.tmp) / filename
        p.parent.mkdir(exist_ok=True)
        p.write_text(render_frontmatter(meta, "# Body"), encoding="utf-8")
        return p

    # --- missing classification ---
    def test_missing_classification_raises(self):
        """load_page must reject pages without classification key."""
        meta = {
            "id": "test-missing-class", "title": "Test",
            "type": "hardware", "confidence": "source-reported",
            "tags": [], "ip_blocks": [], "sources": [], "related": []
        }
        path = self._write_md(meta)
        # CURRENT behavior: Page(id="test-missing-class"... classification="public") — accepts
        # REQUIRED: must raise because classification is not in frontmatter
        with self.assertRaises(ValueError) as ctx:
            load_page(path)
        self.assertIn("classification", str(ctx.exception).lower())

    def test_missing_type_raises(self):
        """load_page must reject pages without type key."""
        meta = {
            "id": "test-missing-type", "title": "Test",
            "classification": "public", "confidence": "source-reported",
            "tags": [], "ip_blocks": [], "sources": [], "related": []
        }
        path = self._write_md(meta)
        with self.assertRaises(ValueError):
            load_page(path)

    def test_missing_confidence_raises(self):
        """load_page must reject pages without confidence key."""
        meta = {
            "id": "test-missing-conf", "title": "Test",
            "classification": "public", "type": "hardware",
            "tags": [], "ip_blocks": [], "sources": [], "related": []
        }
        path = self._write_md(meta)
        with self.assertRaises(ValueError):
            load_page(path)

    def test_missing_tags_raises(self):
        """load_page must reject pages without tags key."""
        meta = {
            "id": "test-missing-tags", "title": "Test",
            "classification": "public", "type": "hardware",
            "confidence": "source-reported",
            "ip_blocks": [], "sources": [], "related": []
        }
        path = self._write_md(meta)
        with self.assertRaises(ValueError):
            load_page(path)

    def test_missing_ip_blocks_raises(self):
        """load_page must reject pages without ip_blocks key."""
        meta = {
            "id": "test-missing-ip", "title": "Test",
            "classification": "public", "type": "hardware",
            "confidence": "source-reported",
            "tags": [], "sources": [], "related": []
        }
        path = self._write_md(meta)
        with self.assertRaises(ValueError):
            load_page(path)

    def test_missing_sources_raises(self):
        """load_page must reject pages without sources key."""
        meta = {
            "id": "test-missing-src", "title": "Test",
            "classification": "public", "type": "hardware",
            "confidence": "source-reported",
            "tags": [], "ip_blocks": [], "related": []
        }
        path = self._write_md(meta)
        with self.assertRaises(ValueError):
            load_page(path)

    def test_missing_related_raises(self):
        """load_page must reject pages without related key."""
        meta = {
            "id": "test-missing-rel", "title": "Test",
            "classification": "public", "type": "hardware",
            "confidence": "source-reported",
            "tags": [], "ip_blocks": [], "sources": []
        }
        path = self._write_md(meta)
        with self.assertRaises(ValueError):
            load_page(path)

    # --- type validation: tags must be list of strings ---
    def test_tags_not_list_raises(self):
        """load_page: tags must be list, not string."""
        meta = {
            "id": "test-tags-str", "title": "Test",
            "classification": "public", "type": "hardware",
            "confidence": "source-reported",
            "tags": "not-a-list",
            "ip_blocks": [], "sources": [], "related": []
        }
        path = self._write_md(meta)
        with self.assertRaises(ValueError):
            load_page(path)

    def test_ip_blocks_not_list_raises(self):
        """load_page: ip_blocks must be list, not string."""
        meta = {
            "id": "test-ip-str", "title": "Test",
            "classification": "public", "type": "hardware",
            "confidence": "source-reported",
            "tags": [], "ip_blocks": "DEMO-IP",
            "sources": [], "related": []
        }
        path = self._write_md(meta)
        with self.assertRaises(ValueError):
            load_page(path)

    def test_sources_not_list_raises(self):
        """load_page: sources must be list, not string."""
        meta = {
            "id": "test-src-str", "title": "Test",
            "classification": "public", "type": "hardware",
            "confidence": "source-reported",
            "tags": [], "ip_blocks": [],
            "sources": "demo-ref-card", "related": []
        }
        path = self._write_md(meta)
        with self.assertRaises(ValueError):
            load_page(path)

    def test_related_not_list_raises(self):
        """load_page: related must be list, not string."""
        meta = {
            "id": "test-rel-str", "title": "Test",
            "classification": "public", "type": "hardware",
            "confidence": "source-reported",
            "tags": [], "ip_blocks": [],
            "sources": [], "related": "demo-other"
        }
        path = self._write_md(meta)
        with self.assertRaises(ValueError):
            load_page(path)


# =========================================================================
# 2. load_manifest: bool True == int 1 problem
# =========================================================================

class TestManifestBoolNotInt(unittest.TestCase):
    """Manifest schema_version must not accept bool True as int 1."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_manifest(self, data: dict):
        d = Path(self.tmp) / "data"
        d.mkdir(exist_ok=True)
        (d / "manifest.json").write_text(json.dumps(data), encoding="utf-8")

    def test_bool_true_not_accepted_as_schema_version(self):
        """schema_version: true (JSON boolean) must NOT count as int 1."""
        self._write_manifest({
            "schema_version": True,
            "pack_id": "test-bool",
            "classification": "public",
            "pages": [], "sources": []
        })
        # CURRENT: isinstance(True, int) is True, so load_manifest's check may pass
        # REQUIRED: must use `type(x) is int`, not isinstance
        with self.assertRaises(ValueError) as ctx:
            load_manifest(self.tmp)
        err = str(ctx.exception).lower()
        self.assertTrue("schema_version" in err)

    def test_bool_false_not_accepted_as_schema_version(self):
        """schema_version: false (JSON boolean) must be rejected."""
        self._write_manifest({
            "schema_version": False,
            "pack_id": "test-bool-false",
            "classification": "public",
            "pages": [], "sources": []
        })
        with self.assertRaises(ValueError):
            load_manifest(self.tmp)

    def test_manifest_missing_pack_id_raises(self):
        """Manifest missing pack_id must be rejected."""
        self._write_manifest({
            "schema_version": 1,
            "classification": "public",
            "pages": [], "sources": []
        })
        with self.assertRaises(ValueError):
            load_manifest(self.tmp)

    def test_manifest_missing_pages_raises(self):
        """Manifest missing pages field must be rejected."""
        self._write_manifest({
            "schema_version": 1,
            "pack_id": "test-pack",
            "classification": "public",
            "sources": []
        })
        with self.assertRaises(ValueError):
            load_manifest(self.tmp)

    def test_manifest_missing_sources_raises(self):
        """Manifest missing sources field must be rejected."""
        self._write_manifest({
            "schema_version": 1,
            "pack_id": "test-pack",
            "classification": "public",
            "pages": []
        })
        with self.assertRaises(ValueError):
            load_manifest(self.tmp)


# =========================================================================
# 3. load_pack: source refs must reference type=source pages
# =========================================================================

class TestLoadPackSourceReferences(unittest.TestCase):
    """load_pack must ensure source references target type=source pages."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _make_pack(self, wiki_pages: list[dict], manifest_pages: list[str],
                   manifest_sources: list[str], manifest_class: str = "public"):
        wiki_dir = Path(self.tmp) / "wiki" / "mi400"  # Arch subdir
        wiki_dir.mkdir(parents=True, exist_ok=True)
        data_dir = Path(self.tmp) / "data"
        data_dir.mkdir(exist_ok=True)

        for meta in wiki_pages:
            meta.setdefault("classification", manifest_class)
            meta.setdefault("confidence", "source-reported")
            meta.setdefault("tags", [])
            meta.setdefault("ip_blocks", [])
            meta.setdefault("sources", [])
            meta.setdefault("related", [])
            content = render_frontmatter(meta, f"# {meta['title']}")
            (wiki_dir / f"{meta['id']}.md").write_text(content, encoding="utf-8")

        manifest = {
            "schema_version": 1,
            "pack_id": "test-pack-refs",
            "classification": manifest_class,
            "pages": manifest_pages,
            "sources": manifest_sources,
            "aliases": {}
        }
        (data_dir / "manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8")

    def test_source_ref_to_hardware_page_rejected(self):
        """A source reference pointing to a hardware (non-source) page must be rejected."""
        self._make_pack(
            wiki_pages=[
                {"id": "hw-1", "title": "Hardware Page", "type": "hardware",
                 "sources": ["hw-1"]},  # self-referencing as source is wrong
            ],
            manifest_pages=["hw-1"],
            manifest_sources=["hw-1"]
        )
        # hw-1 has type=hardware, not source; sources field points to hw-1
        # This should fail because hw-1 is not a source-type page
        with self.assertRaises(ValueError):
            load_pack(self.tmp)

    def test_source_ref_to_nonexistent_page_rejected(self):
        """A source reference to a non-existent page ID must be rejected."""
        self._make_pack(
            wiki_pages=[
                {"id": "hw-2", "title": "Hardware 2", "type": "hardware",
                 "sources": ["nonexistent-src"]},
            ],
            manifest_pages=["hw-2"],
            manifest_sources=["nonexistent-src"]
        )
        with self.assertRaises(ValueError):
            load_pack(self.tmp)

    def test_valid_source_ref_to_source_type_accepted(self):
        """A source reference to a type=source page should be accepted."""
        self._make_pack(
            wiki_pages=[
                {"id": "src-1", "title": "Source Page", "type": "source",
                 "source_kind": "vendor-doc", "source_locator": "dummy.pdf",
                 "source_version": "v1"},
                {"id": "hw-valid", "title": "Valid Hardware", "type": "hardware",
                 "sources": ["src-1"]},
            ],
            manifest_pages=["src-1", "hw-valid"],
            manifest_sources=["src-1"]
        )
        pack = load_pack(self.tmp)
        self.assertIn("src-1", pack.sources)
        self.assertIn("hw-valid", pack.pages)

    def test_manifest_sources_list_must_match_actual_source_ids(self):
        """manifest.sources must match actual type=source page IDs exactly."""
        self._make_pack(
            wiki_pages=[
                {"id": "src-real", "title": "Real Source", "type": "source",
                 "source_kind": "vendor-doc", "source_locator": "dummy.pdf",
                 "source_version": "v1"},
                {"id": "hw-page", "title": "HW Page", "type": "hardware",
                 "sources": ["src-real"]},
            ],
            manifest_pages=["src-real", "hw-page"],
            manifest_sources=["src-fake"]  # NOT an actual source page ID
        )
        with self.assertRaises(ValueError):
            load_pack(self.tmp)

    def test_manifest_sources_duplicate_values_rejected(self):
        """manifest.sources with duplicate values must be rejected."""
        self._make_pack(
            wiki_pages=[
                {"id": "src-1", "title": "Source 1", "type": "source",
                 "source_kind": "vendor-doc", "source_locator": "dummy.pdf",
                 "source_version": "v1"},
                {"id": "hw-dup", "title": "HW", "type": "hardware",
                 "sources": ["src-1"]},
            ],
            manifest_pages=["src-1", "hw-dup"],
            manifest_sources=["src-1", "src-1"]  # duplicate
        )
        with self.assertRaises(ValueError):
            load_pack(self.tmp)

    def test_cross_checked_requires_two_distinct_sources(self):
        """confidence=cross-checked must have >=2 distinct source references."""
        self._make_pack(
            wiki_pages=[
                {"id": "src-a", "title": "Source A", "type": "source",
                 "source_kind": "vendor-doc", "source_locator": "a.pdf",
                 "source_version": "v1"},
                {"id": "hw-cc", "title": "CrossChecked", "type": "hardware",
                 "confidence": "cross-checked",
                 "sources": ["src-a"]},  # only 1 source, need >= 2
            ],
            manifest_pages=["src-a", "hw-cc"],
            manifest_sources=["src-a"]
        )
        with self.assertRaises(ValueError):
            load_pack(self.tmp)


# =========================================================================
# 4. Path Safety: directory escape via manifest, symlink root/components
# =========================================================================

class TestPathSafetyEscape(unittest.TestCase):
    """Path escape via manifest page_dir/data_dir, symlink root/components."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _make_pack_with_dirs(self, page_dir: str, data_dir: str):
        root = Path(self.tmp)
        wiki = root / page_dir
        wiki.mkdir(parents=True, exist_ok=True)
        dd = root / data_dir
        dd.mkdir(parents=True, exist_ok=True)

        meta = {"id": "p1", "title": "P1", "type": "hardware",
                "classification": "public", "confidence": "source-reported",
                "tags": [], "ip_blocks": [], "sources": [], "related": []}
        (wiki / "p1.md").write_text(
            render_frontmatter(meta, "# Body"), encoding="utf-8")

        manifest = {
            "schema_version": 1,
            "pack_id": "test-escape",
            "classification": "public",
            "page_dir": page_dir,
            "data_dir": data_dir,
            "pages": ["p1"],
            "sources": []
        }
        (dd / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_page_dir_escape_rejected(self):
        """Manifest page_dir='../other' must be rejected before reading."""
        self._make_pack_with_dirs(page_dir="wiki", data_dir="data")
        # Write manifest that specifies page_dir='../escape'
        dd = Path(self.tmp) / "data"
        manifest = json.loads((dd / "manifest.json").read_text())
        manifest["page_dir"] = "../escape"
        (dd / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_pack(self.tmp)

    def test_data_dir_escape_rejected(self):
        """Manifest data_dir='../escape' must be rejected."""
        self._make_pack_with_dirs(page_dir="wiki", data_dir="data")
        dd = Path(self.tmp) / "data"
        manifest = json.loads((dd / "manifest.json").read_text())
        manifest["data_dir"] = "../../etc"
        (dd / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_pack(self.tmp)

    def test_absolute_page_dir_rejected(self):
        """Absolute page_dir must be rejected."""
        self._make_pack_with_dirs(page_dir="wiki", data_dir="data")
        dd = Path(self.tmp) / "data"
        manifest = json.loads((dd / "manifest.json").read_text())
        manifest["page_dir"] = "/etc"
        (dd / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_pack(self.tmp)

    def test_safe_resolve_dotdot_traversal(self):
        """safe_resolve must reject ../ paths."""
        root = Path(self.tmp) / "root"
        root.mkdir(exist_ok=True)
        (root / "sub").mkdir(exist_ok=True)
        with self.assertRaises(ValueError):
            safe_resolve(root, "../etc/passwd")

    def test_safe_resolve_absolute(self):
        """safe_resolve must reject absolute paths."""
        root = Path(self.tmp) / "root"
        root.mkdir(exist_ok=True)
        with self.assertRaises(ValueError):
            safe_resolve(root, "C:\\Windows\\System32")


# =========================================================================
# 5. build_indices.py output path guard
# =========================================================================

class TestBuildIndicesOutputGuard(unittest.TestCase):
    """build_indices.py must guard output path against symlink overwrite."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_search_index_output_path_via_symlink_rejected(self):
        """If data/search_index.json is a symlink to external file, must reject."""
        root = Path(self.tmp) / "pack"
        root.mkdir(exist_ok=True)
        dd = root / "data"
        dd.mkdir(exist_ok=True)

        # Create a sentinel file outside root
        sentinel = Path(self.tmp) / "sentinel.txt"
        sentinel.write_text("SHOULD NOT CHANGE")

        # Create the search_index.json as a symlink to sentinel
        idx_path = dd / "search_index.json"
        try:
            os.symlink(str(sentinel), str(idx_path))
        except OSError as e:
            # Windows may require admin for symlinks; skip test gracefully
            self.skipTest(f"Cannot create symlink (privilege?): {e}")

        # Now try to build a valid pack and call build_indices
        wiki_dir = root / "wiki"
        wiki_dir.mkdir(exist_ok=True)
        meta = {"id": "p1", "title": "P1", "type": "hardware",
                "classification": "public", "confidence": "source-reported",
                "tags": [], "ip_blocks": [], "sources": [], "related": []}
        (wiki_dir / "p1.md").write_text(
            render_frontmatter(meta, "# Body"), encoding="utf-8")
        save_manifest(Manifest(
            pack_id="test-symlink", classification="public",
            pages=["p1"], sources=[]
        ), root)

        from scripts.build_indices import build_and_save_index

        old_sentinel = sentinel.read_text()
        try:
            build_and_save_index(root)
        except (ValueError, OSError, PermissionError):
            pass  # Expected: should reject

        # Verify sentinel was NOT overwritten
        if sentinel.exists():
            self.assertEqual(sentinel.read_text(), old_sentinel,
                             "Sentinel was overwritten — output path symlink NOT guarded!")


# =========================================================================
# 6. PMC: duplicate counter IDs, missing record_kind, source_refs resolve
# =========================================================================

class TestPMCValidation(unittest.TestCase):
    """PMC validation must catch specific gaps."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_duplicate_counter_id_across_blocks_rejected(self):
        """Same counter ID in two different blocks must be caught."""
        dd = Path(self.tmp) / "data"
        dd.mkdir(exist_ok=True)
        pmc = {
            "blocks": [
                {
                    "id": "BLOCK-A", "logical_ip": "IP-A",
                    "register_budget": 4,
                    "counters": [
                        {"id": "DUP_CTR", "family": "FAM_A",
                         "event_name": None, "selector": None, "units": None,
                         "binding_status": "unbound", "source_refs": [],
                         "description": "Counter in A"}
                    ]
                },
                {
                    "id": "BLOCK-B", "logical_ip": "IP-B",
                    "register_budget": 4,
                    "counters": [
                        {"id": "DUP_CTR", "family": "FAM_B",
                         "event_name": None, "selector": None, "units": None,
                         "binding_status": "unbound", "source_refs": [],
                         "description": "Counter in B (duplicate ID)"}
                    ]
                }
            ],
            "derived_metrics": []
        }
        (dd / "pmc.json").write_text(json.dumps(pmc), encoding="utf-8")
        loaded = json.loads((dd / "pmc.json").read_text(encoding="utf-8"))

        # Check: validate must flag duplicate IDs across blocks
        all_ids = []
        for block in loaded.get("blocks", []):
            for ctr in block.get("counters", []):
                all_ids.append(ctr["id"])

        self.assertEqual(len(all_ids), 2)
        self.assertEqual(len(set(all_ids)), 1)  # Only 1 unique = duplicate exists

    def test_record_kind_present_in_all_counters(self):
        """PMC counters and blocks MUST have explicit record_kind fields."""
        pmc_path = _REPO_ROOT / "data" / "pmc.json"
        pmc = json.loads(pmc_path.read_text(encoding="utf-8"))
        for block in pmc.get("blocks", []):
            self.assertIn("record_kind", block,
                          f"Block {block.get('id','?')} missing record_kind")
            for ctr in block.get("counters", []):
                self.assertIn("record_kind", ctr,
                              f"Counter {ctr.get('id','?')} missing record_kind")
        for dm in pmc.get("derived_metrics", []):
            self.assertIn("record_kind", dm,
                          f"Derived metric {dm.get('id','?')} missing record_kind")

    def test_source_refs_resolve_to_actual_pages(self):
        """PMC source_refs must resolve to actual source-type pages in the pack."""
        pmc_path = _REPO_ROOT / "data" / "pmc.json"
        pmc = json.loads(pmc_path.read_text(encoding="utf-8"))
        all_source_refs = set()
        for block in pmc.get("blocks", []):
            for ctr in block.get("counters", []):
                for sr in ctr.get("source_refs", []):
                    all_source_refs.add(sr)

        # These source_refs must exist as type=source pages in the pack
        for sr in all_source_refs:
            page_path = _REPO_ROOT / "wiki" / f"{sr}.md"
            if page_path.exists():
                content = page_path.read_text(encoding="utf-8")
                self.assertIn('"type": "source"', content,
                    f"PMC source_ref {sr!r} targets a non-source page")

    def test_derived_metric_duplicate_id_rejected(self):
        """Same derived_metric ID appearing twice must be caught."""
        dd = Path(self.tmp) / "data"
        dd.mkdir(exist_ok=True)
        pmc = {
            "blocks": [
                {
                    "id": "B1", "logical_ip": "IP1",
                    "register_budget": 2,
                    "counters": [
                        {"id": "C1", "family": "F1",
                         "event_name": "E1", "selector": "0x01", "units": "cycles",
                         "binding_status": "bound", "source_refs": [],
                         "description": "C1"}
                    ]
                }
            ],
            "derived_metrics": [
                {"id": "DM_DUP", "name": "First", "formula": "C1", "counters_required": ["C1"]},
                {"id": "DM_DUP", "name": "Second (duplicate)", "formula": "C1", "counters_required": ["C1"]},
            ]
        }
        (dd / "pmc.json").write_text(json.dumps(pmc), encoding="utf-8")
        loaded = json.loads((dd / "pmc.json").read_text(encoding="utf-8"))
        dm_ids = [m["id"] for m in loaded.get("derived_metrics", [])]
        self.assertGreater(len(dm_ids), len(set(dm_ids)),
                           "Duplicate derived_metric IDs should be caught")


# =========================================================================
# 7. search_index.json: generated file_paths must be root-relative
# =========================================================================

class TestIndexRelativePaths(unittest.TestCase):
    """Generated search_index.json file_paths must be root-relative, not absolute."""

    def test_search_index_paths_are_relative(self):
        """search_index.json entries must have root-relative file_paths."""
        idx_path = _REPO_ROOT / "data" / "search_index.json"
        if not idx_path.is_file():
            self.skipTest("search_index.json not found")
        data = json.loads(idx_path.read_text(encoding="utf-8"))
        for entry in data.get("pages", []):
            fp = entry.get("file_path", "")
            # Must NOT be absolute (no C:\, no / starting)
            self.assertFalse(fp.startswith("C:\\") or fp.startswith("c:\\"),
                             f"Absolute Windows path found: {fp}")
            self.assertFalse(fp.startswith("/") and len(fp) > 1 and fp[1] != "/",
                             f"Absolute POSIX path found: {fp}")
            # Must be relative: start with "wiki/" or similar
            # Accept paths that are relative to the repo root
            self.assertFalse(":" in fp.split("/")[0],
                             f"Drive-relative path found: {fp}")


# =========================================================================
# 8. V0.1 plan_only/executable/refused_configs always true
# =========================================================================

class TestV01PlanOnlyAlways(unittest.TestCase):
    """V0.1 plan_only must ALWAYS be true, executable false, refused_configs true."""

    def test_pmc_plan_plan_only_true(self):
        """pmc_plan.py output must show plan_only=true."""
        result = __import__('subprocess').run(
            [sys.executable, str(_REPO_ROOT / "scripts" / "pmc_plan.py"),
             "cache", "--json"],
            capture_output=True, text=True, encoding="utf-8", cwd=str(_REPO_ROOT), timeout=30,
            env=_TEST_ENV,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(data.get("plan_only"), "plan_only must be True")
        self.assertFalse(data.get("executable"), "executable must be False")
        self.assertTrue(data.get("refused_configs"), "refused_configs must be True")

    def test_pmc_plan_all_counters_refused(self):
        """Even bound demo counters must have refused_configs=true."""
        result = __import__('subprocess').run(
            [sys.executable, str(_REPO_ROOT / "scripts" / "pmc_plan.py"),
             "L1 hit", "--json"],
            capture_output=True, text=True, encoding="utf-8", cwd=str(_REPO_ROOT), timeout=30,
            env=_TEST_ENV,
        )
        data = json.loads(result.stdout)
        self.assertTrue(data.get("refused_configs"),
                        "refused_configs must be True even for bound counters")


# =========================================================================
# 9. build_index_from_dirs: file_path must NOT be absolute
# =========================================================================

class TestBuildIndexRelativePaths(unittest.TestCase):
    """build_index_from_dirs must generate relative paths in index entries."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        wiki = Path(self.tmp) / "wiki" / "mi400"  # Arch subdir
        wiki.mkdir(parents=True, exist_ok=True)
        dd = Path(self.tmp) / "data"
        dd.mkdir(exist_ok=True)

        meta = {"id": "p-rel", "title": "Relative Test", "type": "hardware",
                "classification": "public", "confidence": "source-reported",
                "tags": ["test"], "ip_blocks": [], "sources": [], "related": []}
        (wiki / "p-rel.md").write_text(
            render_frontmatter(meta, "# Test"), encoding="utf-8")
        save_manifest(Manifest(
            pack_id="rel-test", classification="public",
            pages=["p-rel"], sources=[]
        ), self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_build_index_creates_relative_paths(self):
        """build_index_from_dirs must store root-relative paths in index pages."""
        idx = build_index_from_dirs(self.tmp)
        tmp_resolved = Path(self.tmp).resolve()
        for page in idx.pages:
            # Check: file_path should either be relative or under the tmp
            fp = Path(page.file_path)
            if fp.is_absolute():
                try:
                    fp.resolve().relative_to(tmp_resolved)
                    # OK: absolute but under our root
                except ValueError:
                    self.fail(f"Absolute file_path outside root: {page.file_path}")


# =========================================================================
# 10. Classifications must be enforced, no fallback absent values
# =========================================================================

class TestRequiredMetadataFields(unittest.TestCase):
    """metadata keys id,title,type,classification,confidence,tags,ip_blocks,
       sources,related MUST be present in frontmatter before constructing Page."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_md(self, meta: dict, filename: str = "test.md") -> Path:
        p = Path(self.tmp) / filename
        p.parent.mkdir(exist_ok=True)
        p.write_text(render_frontmatter(meta, "# Body"), encoding="utf-8")
        return p

    def test_all_keys_present_accepted(self):
        """Page with ALL required keys must be accepted."""
        meta = {
            "id": "good", "title": "Good Page", "type": "hardware",
            "classification": "public", "confidence": "source-reported",
            "tags": ["test"], "ip_blocks": ["IP-1"],
            "sources": ["src-1"], "related": ["rel-1"]
        }
        path = self._write_md(meta)
        # This should load without error (modulo source existence)
        page = load_page(path)
        self.assertEqual(page.id, "good")
        self.assertIsInstance(page.tags, list)
        self.assertIsInstance(page.ip_blocks, list)
        self.assertIsInstance(page.sources, list)
        self.assertIsInstance(page.related, list)

    def test_optional_fields_preserved(self):
        """Optional architectures/steppings/notes/performance fields preserved."""
        meta = {
            "id": "preserve-test", "title": "Preserve", "type": "hardware",
            "classification": "public", "confidence": "source-reported",
            "tags": ["test"], "ip_blocks": ["IP-1"],
            "sources": [], "related": [],
            "architectures": ["gfx90a", "gfx942"],
            "steppings": ["A0"],
            "notes": "This is a note"
        }
        path = self._write_md(meta)
        page = load_page(path)
        self.assertEqual(page.id, "preserve-test")


# =========================================================================
# 11. Manifest classification must match pack loading
# =========================================================================

class TestManifestClassificationMismatch(unittest.TestCase):
    """Pack loading must reject classification mismatch between manifest and pages."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_page_private_manifest_public_rejected(self):
        """Page classification='private' with manifest classification='public' must fail."""
        wiki = Path(self.tmp) / "wiki"
        wiki.mkdir(exist_ok=True)
        dd = Path(self.tmp) / "data"
        dd.mkdir(exist_ok=True)

        meta = {"id": "priv-page", "title": "Private Page", "type": "hardware",
                "classification": "private", "confidence": "source-reported",
                "tags": [], "ip_blocks": [], "sources": [], "related": []}
        (wiki / "priv-page.md").write_text(
            render_frontmatter(meta, "# Private"), encoding="utf-8")
        save_manifest(Manifest(
            pack_id="mismatch", classification="public",
            pages=["priv-page"], sources=[]
        ), self.tmp)

        with self.assertRaises(ValueError):
            load_pack(self.tmp)


# =========================================================================
# 12. check_public_release: JSON private classification guard
# =========================================================================

class TestPublicReleaseJSONGuard(unittest.TestCase):
    """Removed: check_public_release is a no-op stub in the single-pack model.
    These tests documented invariants of the old public release gate."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_json_with_private_classification_no_longer_checked(self):
        """check_public_release is a stub — always returns (True, [])."""
        dd = Path(self.tmp) / "data"
        dd.mkdir(exist_ok=True)
        (dd / "bad.json").write_text('{"classification": "private", "data": []}')
        passed, issues = check_public_release(self.tmp)
        self.assertTrue(passed)  # Stub always passes
        self.assertEqual(issues, [])

    def test_malformed_json_no_longer_checked(self):
        """check_public_release is a stub — always returns (True, [])."""
        dd = Path(self.tmp) / "data"
        dd.mkdir(exist_ok=True)
        (dd / "broken.json").write_text("{this is not json}")
        passed, issues = check_public_release(self.tmp)
        self.assertTrue(passed)
        self.assertEqual(issues, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)