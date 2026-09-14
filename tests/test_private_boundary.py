"""
Tests for the single-repo private-knowledge boundary.

The protection model changed from "public and private roots must be disjoint
directories" to "private content is never published or returned without an
explicit opt-in". These tests pin the new contract:

  1. A private root nested inside the public root is ACCEPTED, but only under
     a reserved private-area name (knowledge-private/).
  2. Default query / validate / index runs return ZERO private pages even
     though the private pack sits inside the repo.
  3. scripts/install.py can never copy anything out of a private area.
  4. Explicit opt-in (--include-private, explicit --private-root) DOES return
     private pages.
  5. Path safety (safe_resolve traversal + symlink rejection) is unchanged.

Run with:
    python -m unittest tests.test_private_boundary -v
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT))

from lib.wiki_core import (  # noqa: E402
    DEFAULT_PRIVATE_SUBDIR,
    PRIVATE_AREA_NAMES,
    build_index_from_dirs,
    check_public_release,
    default_private_root,
    is_private_path,
    load_pack,
    private_area_roots,
    resolve_private_root,
    safe_resolve,
    validate_roots,
)

PYTHON = sys.executable


# =======================================================================
# Fixture: a public pack with a nested private pack inside it
# =======================================================================

def _page(pid: str, title: str, classification: str, body: str) -> str:
    meta = {
        "id": pid,
        "title": title,
        "type": "hardware",
        "classification": classification,
        "confidence": "source-reported",
        "tags": ["cache"],
        "ip_blocks": ["DEMO-IP"],
        "sources": [],
        "related": [],
    }
    return "---\n" + json.dumps(meta, indent=2) + "\n---\n\n" + body + "\n"


def _manifest(pack_id: str, classification: str, pages: list[str]) -> str:
    return json.dumps({
        "schema_version": 1,
        "pack_id": pack_id,
        "classification": classification,
        "page_dir": "wiki",
        "source_dir": "sources",
        "data_dir": "data",
        "pages": sorted(pages),
        "sources": [],
        "aliases": {},
    }, indent=2) + "\n"


def _make_nested_fixture(tmp: str) -> tuple[Path, Path]:
    """Public pack at <tmp>/repo with a private pack at <tmp>/repo/knowledge-private."""
    pub = Path(tmp) / "repo"
    (pub / "wiki").mkdir(parents=True)
    (pub / "data").mkdir(parents=True)
    (pub / "wiki" / "pub-page.md").write_text(
        _page("pub-page", "Public Cache Page", "public", "Public cache bandwidth notes."),
        encoding="utf-8",
    )
    (pub / "data" / "manifest.json").write_text(
        _manifest("public-pack", "public", ["pub-page"]), encoding="utf-8"
    )

    priv = pub / DEFAULT_PRIVATE_SUBDIR
    (priv / "wiki").mkdir(parents=True)
    (priv / "data").mkdir(parents=True)
    (priv / "wiki" / "priv-page.md").write_text(
        _page("priv-page", "Private Cache Page", "private", "Private cache bandwidth notes."),
        encoding="utf-8",
    )
    (priv / "data" / "manifest.json").write_text(
        _manifest("private-pack", "private", ["priv-page"]), encoding="utf-8"
    )
    return pub, priv


# =======================================================================
# 1. validate_roots: containment replaces disjointness
# =======================================================================

class TestValidateRootsContainment(unittest.TestCase):
    """These would FAIL before the change: nesting used to be rejected outright."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_private_inside_public_reserved_area_accepted(self):
        pub = Path(self.tmp) / "public"
        priv = pub / DEFAULT_PRIVATE_SUBDIR
        priv.mkdir(parents=True)
        validate_roots(pub, priv)  # must not raise

    def test_private_deeper_inside_reserved_area_accepted(self):
        pub = Path(self.tmp) / "public"
        priv = pub / DEFAULT_PRIVATE_SUBDIR / "pack-a"
        priv.mkdir(parents=True)
        validate_roots(pub, priv)  # must not raise

    def test_private_inside_public_unreserved_still_rejected(self):
        """Nesting is not a blanket permission: the area name is the contract."""
        pub = Path(self.tmp) / "public"
        priv = pub / "wiki"
        priv.mkdir(parents=True)
        with self.assertRaises(ValueError) as ctx:
            validate_roots(pub, priv)
        self.assertIn("not a recognized private area", str(ctx.exception))

    def test_public_inside_private_still_rejected(self):
        priv = Path(self.tmp) / "private"
        pub = priv / "public"
        pub.mkdir(parents=True)
        with self.assertRaises(ValueError):
            validate_roots(pub, priv)

    def test_equal_roots_still_rejected(self):
        root = Path(self.tmp) / "same"
        root.mkdir()
        with self.assertRaises(ValueError):
            validate_roots(root, root)

    def test_disjoint_roots_still_accepted(self):
        pub = Path(self.tmp) / "public"
        priv = Path(self.tmp) / "private"
        pub.mkdir()
        priv.mkdir()
        validate_roots(pub, priv)


# =======================================================================
# 2. Private-area predicates and discovery
# =======================================================================

class TestPrivateAreaPredicates(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.pub, self.priv = _make_nested_fixture(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_is_private_path_true_inside_area(self):
        self.assertTrue(is_private_path(self.pub, self.priv / "wiki" / "priv-page.md"))
        self.assertTrue(is_private_path(self.pub, f"{DEFAULT_PRIVATE_SUBDIR}/wiki/x.md"))

    def test_is_private_path_false_for_public_content(self):
        self.assertFalse(is_private_path(self.pub, self.pub / "wiki" / "pub-page.md"))
        self.assertFalse(is_private_path(self.pub, "wiki/pub-page.md"))

    def test_is_private_path_handles_nonexistent_paths(self):
        self.assertTrue(is_private_path(self.pub, f"{DEFAULT_PRIVATE_SUBDIR}/nope/x.md"))
        self.assertFalse(is_private_path(self.pub, "wiki/nope.md"))

    def test_private_area_roots_lists_existing_areas(self):
        names = [p.name for p in private_area_roots(self.pub)]
        self.assertIn(DEFAULT_PRIVATE_SUBDIR, names)

    def test_default_private_root_discovers_in_repo_pack(self):
        found = default_private_root(self.pub)
        self.assertIsNotNone(found)
        self.assertEqual(found.resolve(), self.priv.resolve())

    def test_discovery_is_not_opt_in(self):
        """Discoverable without env vars, but never loaded without opt-in."""
        self.assertIsNone(resolve_private_root(self.pub, None, opted_in=False))
        self.assertEqual(
            resolve_private_root(self.pub, None, opted_in=True).resolve(),
            self.priv.resolve(),
        )

    def test_explicit_path_beats_env_and_default(self):
        os.environ["MI_KERNEL_KB_ROOT"] = str(Path(self.tmp) / "elsewhere")
        try:
            got = resolve_private_root(self.pub, str(self.priv), opted_in=True)
            self.assertEqual(Path(got).resolve(), self.priv.resolve())
            # env still wins over the in-repo default when no explicit path
            got2 = resolve_private_root(self.pub, None, opted_in=True)
            self.assertEqual(Path(got2).name, "elsewhere")
        finally:
            del os.environ["MI_KERNEL_KB_ROOT"]


# =======================================================================
# 3. Default runs return ZERO private pages
# =======================================================================

class TestDefaultScopeIsPublicOnly(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.pub, self.priv = _make_nested_fixture(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_public_pack_load_sees_no_private_pages(self):
        pack = load_pack(self.pub)
        self.assertEqual(sorted(pack.pages), ["pub-page"])

    def test_default_index_has_zero_private_pages(self):
        idx = build_index_from_dirs(self.pub, None)
        self.assertEqual([p.id for p in idx.pages], ["pub-page"])
        self.assertEqual(
            [p for p in idx.pages if p.classification == "private"], []
        )

    def test_default_search_returns_zero_private_pages(self):
        idx = build_index_from_dirs(self.pub, None)
        hits = idx.search("cache", limit=50)
        self.assertTrue(hits)
        self.assertEqual([h for h in hits if h.classification == "private"], [])

    def test_release_gate_ignores_private_area(self):
        """A private page, a private JSON and a .pdf inside the area must not
        fail the public gate — the area is off the release surface entirely."""
        (self.priv / "data" / "secret.json").write_text(
            json.dumps({"classification": "private", "x": 1}), encoding="utf-8"
        )
        (self.priv / "leak.pdf").write_bytes(b"%PDF-1.4 not for release")
        passed, issues = check_public_release(self.pub)
        self.assertTrue(passed, msg=f"unexpected issues: {issues}")

    def test_release_gate_still_catches_private_page_in_public_wiki(self):
        """Path-safety and the gate itself are not weakened."""
        (self.pub / "wiki" / "leak.md").write_text(
            _page("leak", "Leaked", "private", "oops"), encoding="utf-8"
        )
        passed, issues = check_public_release(self.pub)
        self.assertFalse(passed)
        self.assertTrue(any("PRIVATE page in public release" in i for i in issues))


# =======================================================================
# 4. Explicit opt-in DOES return private pages
# =======================================================================

class TestExplicitOptIn(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.pub, self.priv = _make_nested_fixture(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_opt_in_index_includes_nested_private_pages(self):
        idx = build_index_from_dirs(self.pub, self.priv)
        ids = sorted(p.id for p in idx.pages)
        self.assertEqual(ids, ["priv-page", "pub-page"])

    def test_opt_in_search_returns_private_page(self):
        idx = build_index_from_dirs(self.pub, self.priv)
        hits = idx.search("cache", classification=None, limit=50)
        self.assertIn("priv-page", [h.id for h in hits])

    def test_private_pages_keep_private_classification(self):
        pack = load_pack(self.priv)
        self.assertEqual(pack.manifest.classification, "private")
        self.assertEqual(pack.pages["priv-page"].classification, "private")


# =======================================================================
# 5. Installer denies the private area
# =======================================================================

class TestInstallerPrivateDeny(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        sys.path.insert(0, str(_REPO_ROOT / "scripts"))
        import install as _install  # noqa: E402
        self.install_mod = _install

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_allowlist_contains_no_private_area_path(self):
        for rel in self.install_mod.RELEASE_ALLOWLIST:
            self.assertFalse(
                self.install_mod.is_denied_release_path(rel),
                msg=f"allowlist entry is inside a private area: {rel}",
            )
            for name in PRIVATE_AREA_NAMES:
                self.assertFalse(
                    rel.replace("\\", "/").startswith(f"{name}/"),
                    msg=f"allowlist entry is inside {name}/: {rel}",
                )

    def test_is_denied_release_path(self):
        self.assertTrue(
            self.install_mod.is_denied_release_path(f"{DEFAULT_PRIVATE_SUBDIR}/wiki/x.md")
        )
        self.assertTrue(
            self.install_mod.is_denied_release_path(
                f"{DEFAULT_PRIVATE_SUBDIR}\\data\\pmc.json"
            )
        )
        self.assertTrue(self.install_mod.is_denied_release_path(DEFAULT_PRIVATE_SUBDIR))
        self.assertFalse(self.install_mod.is_denied_release_path("wiki/demo-l1-cache.md"))

    def test_install_refuses_private_entry_injected_into_allowlist(self):
        """If a private path ever reaches the allowlist, install must refuse."""
        aiter = Path(self.tmp) / "aiter"
        (aiter / "aiter").mkdir(parents=True)
        (aiter / "setup.py").write_text("# fake aiter\n", encoding="utf-8")

        original = list(self.install_mod.RELEASE_ALLOWLIST)
        try:
            self.install_mod.RELEASE_ALLOWLIST.append(
                f"{DEFAULT_PRIVATE_SUBDIR}/wiki/priv-page.md"
            )
            ok, log = self.install_mod.install(_REPO_ROOT, aiter, dry_run=True)
            self.assertFalse(ok)
            self.assertTrue(
                any("private area" in line.lower() for line in log),
                msg=f"log did not mention the private-area denial: {log}",
            )
        finally:
            self.install_mod.RELEASE_ALLOWLIST[:] = original

        # Nothing was written.
        self.assertFalse((aiter / ".claude").exists())

    def test_dry_run_install_omits_private_area(self):
        aiter = Path(self.tmp) / "aiter2"
        (aiter / "aiter").mkdir(parents=True)
        (aiter / "setup.py").write_text("# fake aiter\n", encoding="utf-8")

        ok, log = self.install_mod.install(_REPO_ROOT, aiter, dry_run=True)
        self.assertTrue(ok, msg="\n".join(log))
        for line in log:
            if line.strip().startswith("Would copy:"):
                for name in PRIVATE_AREA_NAMES:
                    self.assertNotIn(f"{name}/", line.replace("\\", "/"))

    # -- internal markers must not ride along in released files ---------
    #
    # The private-AREA check above is about location. This one is about
    # content: an allowlisted file can sit entirely outside
    # knowledge-private/ and still publish internal infrastructure or
    # unreleased device codenames. Split into fragments so this test file
    # is not itself a greppable list.
    INTERNAL_MARKERS = [
        "srdcws",                      # internal git host
        "gfx" + "1250",                # unreleased ISA targets
        "MI" + "430", "MI" + "450",
        "aqui" + "la", "helio" + "sp",  # internal program codenames
        "opus_" + "gemm", "dcg" + "pu",
        "XDL" + "MACC", "SIDE" + "MACC",
        "SQ_PERF" + "_SEL", "GL1C_PERF" + "_SEL", "GL2C_PERF" + "_SEL",
    ]

    def test_released_files_contain_no_internal_markers(self):
        offenders = []
        for rel in self.install_mod.RELEASE_ALLOWLIST:
            src = _REPO_ROOT / rel
            if not src.is_file():
                continue
            try:
                content = src.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for marker in self.INTERNAL_MARKERS:
                if marker in content:
                    offenders.append(f"{rel}: {marker}")
        self.assertEqual(
            offenders, [],
            msg=(
                "internal markers found in files install.py would publish; "
                "remove the entry from RELEASE_ALLOWLIST or scrub the file: "
                f"{offenders}"
            ),
        )

    def test_tests_dir_is_not_distributed(self):
        """Test suites are internal: they encode internal codenames and
        repo-local paths, and are never needed by an installed skill."""
        shipped = [
            rel for rel in self.install_mod.RELEASE_ALLOWLIST
            if rel.replace("\\", "/").startswith("tests/")
        ]
        self.assertEqual(shipped, [], msg=f"tests/ entries in allowlist: {shipped}")


# =======================================================================
# 6. Path safety is NOT weakened
# =======================================================================

class TestPathSafetyUnchanged(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.pub, self.priv = _make_nested_fixture(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_traversal_still_rejected(self):
        with self.assertRaises(ValueError):
            safe_resolve(self.pub, "../outside.md")
        with self.assertRaises(ValueError):
            safe_resolve(self.pub, f"{DEFAULT_PRIVATE_SUBDIR}/../../outside.md")

    def test_absolute_path_still_rejected(self):
        with self.assertRaises(ValueError):
            safe_resolve(self.pub, str(self.priv / "wiki" / "priv-page.md"))

    def test_private_area_is_reachable_by_safe_resolve_but_flagged(self):
        """safe_resolve is containment, not authorization: it still resolves the
        path (it IS inside the root), and is_private_path is what gates it."""
        p = safe_resolve(self.pub, f"{DEFAULT_PRIVATE_SUBDIR}/wiki/priv-page.md")
        self.assertTrue(p.is_file())
        self.assertTrue(is_private_path(self.pub, p))


# =======================================================================
# 7. Real-repo CLI behaviour (the actual migrated layout)
# =======================================================================

def _run(*args, env: dict | None = None) -> subprocess.CompletedProcess:
    run_env = dict(os.environ)
    run_env.pop("MI_KERNEL_KB_ROOT", None)
    # Private pages contain non-cp1252 characters (e.g. U+2192). Without this
    # the Windows default console codec raises UnicodeEncodeError inside the
    # CLI — unrelated to the private/public boundary under test.
    run_env["PYTHONIOENCODING"] = "utf-8"
    if env:
        run_env.update(env)
    return subprocess.run(
        [PYTHON, *args], capture_output=True, text=True,
        cwd=str(_REPO_ROOT), timeout=120, env=run_env,
    )


class TestRealRepoCLIBoundary(unittest.TestCase):
    """Exercises the migrated single-repo layout end to end."""

    @classmethod
    def setUpClass(cls):
        cls.private_root = _REPO_ROOT / DEFAULT_PRIVATE_SUBDIR
        if not (cls.private_root / "data" / "manifest.json").is_file():
            raise unittest.SkipTest(
                f"in-repo private pack not present at {cls.private_root}"
            )

    def test_query_default_returns_zero_private_pages(self):
        r = _run("scripts/query.py", "", "--all", "--json", "--limit", "500")
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        pages = json.loads(r.stdout)
        self.assertTrue(pages)
        self.assertEqual(
            [p["id"] for p in pages if p["classification"] == "private"], []
        )

    def test_query_include_private_needs_no_env_var(self):
        """In-repo default is discoverable: --include-private alone is enough."""
        r = _run("scripts/query.py", "", "--all", "--include-private",
                 "--json", "--limit", "500")
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        pages = json.loads(r.stdout)
        private = [p for p in pages if p["classification"] == "private"]
        self.assertTrue(private, msg="opt-in returned no private pages")
        self.assertTrue(all(p.get("classification_marker") == "[PRIVATE]"
                            for p in private))

    def test_env_var_alone_does_not_leak_private(self):
        r = _run("scripts/query.py", "", "--all", "--json", "--limit", "500",
                 env={"MI_KERNEL_KB_ROOT": str(self.private_root)})
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        pages = json.loads(r.stdout)
        self.assertEqual(
            [p["id"] for p in pages if p["classification"] == "private"], []
        )

    def test_env_var_still_supported_with_opt_in(self):
        r = _run("scripts/query.py", "", "--all", "--include-private",
                 "--json", "--limit", "500",
                 env={"MI_KERNEL_KB_ROOT": str(self.private_root)})
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        pages = json.loads(r.stdout)
        self.assertTrue([p for p in pages if p["classification"] == "private"])

    def test_get_page_path_into_private_area_refused_without_opt_in(self):
        sample = next((self.private_root / "wiki").glob("*.md"))
        rel = f"{DEFAULT_PRIVATE_SUBDIR}/wiki/{sample.name}"
        r = _run("scripts/get_page.py", "--path", rel, "--json")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("include-private", r.stderr.lower())

    def test_get_page_path_into_private_area_allowed_with_opt_in(self):
        sample = next((self.private_root / "wiki").glob("*.md"))
        rel = f"{DEFAULT_PRIVATE_SUBDIR}/wiki/{sample.name}"
        r = _run("scripts/get_page.py", "--path", rel, "--include-private", "--json")
        self.assertEqual(r.returncode, 0, msg=r.stderr)

    def test_validate_default_run_is_public_only_and_clean(self):
        r = _run("scripts/validate.py", "--json")
        self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
        out = json.loads(r.stdout)
        self.assertTrue(out["passed"], msg=out["errors"])

    def test_repo_status_excludes_private_area(self):
        r = _run("scripts/repo_status.py", "--json")
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["scope"], "public-only")
        self.assertIn(DEFAULT_PRIVATE_SUBDIR, out["private_areas_excluded"])
        # the private pack's ~47 pages must not show up in the public counts
        pack = load_pack(_REPO_ROOT)
        self.assertEqual(sum(out["pages_by_type"].values()), len(pack.pages))

    def test_build_indices_default_writes_public_only_index(self):
        r = _run("scripts/build_indices.py")
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        idx = json.loads(
            (_REPO_ROOT / "data" / "search_index.json").read_text(encoding="utf-8")
        )
        self.assertEqual(idx["classification"], "public")
        self.assertEqual(
            [e for e in idx["pages"] if e["classification"] == "private"], []
        )

    def test_analyze_default_rulepack_is_the_public_demo_pack(self):
        """Private rule packs require an explicit --rules path."""
        sys.path.insert(0, str(_REPO_ROOT / "scripts"))
        import analyze as _analyze  # noqa: E402
        self.assertFalse(is_private_path(_REPO_ROOT, _analyze.DEFAULT_RULEPACK))
        self.assertTrue((self.private_root / "rules" / "manifest.json").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
