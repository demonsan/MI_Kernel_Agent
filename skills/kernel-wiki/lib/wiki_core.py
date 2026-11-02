"""
kernel-wiki core library — stdlib-only, Python >=3.10.

Provides:
  - Frontmatter parsing (JSON object subset between --- fences)
  - Page/source/manifest model validation
  - Classification & controlled vocabulary
  - Arch-partitioned wiki loading (wiki/<arch>/ subdirectories)
  - Index building and lexical (tag+IP+arch-boosted) search
  - Path safety (traversal/symlink escape prevention)
  - Single-pack validated loading used by ALL CLIs
  - Configurable alias maps (including Chinese query aliases)

Single internal-only pack. No public/private dual-pack machinery.
Pages carry an "arch" field matching their wiki/<arch>/ directory.
Default scope returns all pages; --arch filter scopes by architecture.

No PyYAML: frontmatter is parsed via json.loads.
No network calls. No hardware execution.
"""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Optional

# -- schema version --------------------------------------------------
SCHEMA_VERSION = 1

# -- controlled vocabularies -----------------------------------------

CLASSIFICATIONS = frozenset({"public", "private", "internal"})

CONFIDENCE_VALUES = frozenset({
    "source-reported", "cross-checked", "inferred",
    "experimental", "measured",
})

PAGE_TYPES = frozenset({
    "hardware", "instruction", "counter", "pattern",
    "technique", "integration", "source",
})

SOURCE_KINDS = frozenset({
    "register-spec", "isa-manual", "vendor-doc", "kernel-source",
    "profiler-output", "benchmark-log", "white-paper",
    "presentation", "internal-memo", "other",
})

BINDING_STATUSES = frozenset({
    "bound", "unbound", "partially-bound", "unknown",
})

RECORD_KINDS = frozenset({
    "coverage-family", "bound-event", "derived-metric",
})

# Arch values — the arch field on a page must match its directory
# "common" is the value for arch-neutral methodology pages.
KNOWN_ARCHES = frozenset({"mi300", "mi350", "mi400", "common"})

# -- alias maps for query expansion ----------------------------------

DEFAULT_ALIAS_MAP: dict[str, list[str]] = {
    # Chinese -> English concept aliases
    "l1": ["L1", "level1", "一级缓存"],
    "l2": ["L2", "level2", "二级缓存"],
    "缓存": ["cache", "L1", "L2"],
    "带宽": ["bandwidth", "BW"],
    "延迟": ["latency"],
    "命中率": ["hit rate", "hit"],
    "缺失": ["miss"],
    "占用率": ["occupancy"],
    "发散": ["divergence", "branch"],
    "合并": ["coalescing", "coalesced"],
    "瓦片": ["tile", "tiling"],
    "计数器": ["counter", "PMC", "perfmon"],
    "张量": ["tensor", "TDM"],
    "dma": ["DMA", "TDM", "async copy", "tensor data mover"],
}


def load_alias_map(manifest_aliases: dict[str, list[str]] | None = None) -> dict[str, list[str]]:
    """Return merged alias map: defaults overridden/merged with pack-local aliases."""
    merged: dict[str, list[str]] = dict(DEFAULT_ALIAS_MAP)
    if manifest_aliases:
        for k, v in manifest_aliases.items():
            key = k.lower()
            if key in merged:
                merged[key] = merged[key] + [x for x in v if x not in merged[key]]
            else:
                merged[key] = list(v)
    return merged


# -- data models -----------------------------------------------------

@dataclass
class SourceRef:
    """A reference to a source document. Legacy alias preserved for tests."""
    id: str
    classification: str = "internal"
    kind: str = "other"
    locator: str = ""
    version: str = ""

    def validate(self) -> list[str]:
        errs = []
        if self.classification not in CLASSIFICATIONS:
            errs.append(f"SourceRef {self.id}: invalid classification {self.classification!r}")
        if self.kind not in SOURCE_KINDS:
            errs.append(f"SourceRef {self.id}: invalid kind {self.kind!r}")
        return errs


@dataclass
class Page:
    """A wiki page with JSON-frontmatter metadata and markdown body."""
    id: str
    title: str
    type: str                         # PAGE_TYPES
    classification: str = "internal"
    confidence: str = "source-reported"
    tags: list[str] = field(default_factory=list)
    ip_blocks: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)        # source IDs
    related: list[str] = field(default_factory=list)        # page IDs
    arch: str = ""                   # KNOWN_ARCHES value, or "" (legacy)
    # Optional fields
    source_kind: str = ""
    source_locator: str = ""
    source_version: str = ""
    performance_claims: list[dict] = field(default_factory=list)
    body: str = ""
    file_path: str = ""

    def validate(self) -> list[str]:
        errs = []
        if not self.id or not isinstance(self.id, str):
            errs.append(f"Page: missing or invalid id")
        if not self.title or not isinstance(self.title, str):
            errs.append(f"Page {self.id!r}: missing title")
        if self.type not in PAGE_TYPES:
            errs.append(f"Page {self.id!r}: invalid type {self.type!r}")
        if self.classification not in CLASSIFICATIONS:
            errs.append(f"Page {self.id!r}: invalid classification {self.classification!r}")
        if self.confidence not in CONFIDENCE_VALUES:
            errs.append(f"Page {self.id!r}: invalid confidence {self.confidence!r}")
        if not isinstance(self.tags, list):
            errs.append(f"Page {self.id!r}: tags must be a list of strings")
        else:
            for t in self.tags:
                if not isinstance(t, str) or not t:
                    errs.append(f"Page {self.id!r}: invalid tag {t!r}")
        if not isinstance(self.ip_blocks, list):
            errs.append(f"Page {self.id!r}: ip_blocks must be a list of strings")
        else:
            for ip in self.ip_blocks:
                if not isinstance(ip, str) or not ip:
                    errs.append(f"Page {self.id!r}: invalid ip_block {ip!r}")
        if not isinstance(self.sources, list):
            errs.append(f"Page {self.id!r}: sources must be a list of strings")
        if not isinstance(self.related, list):
            errs.append(f"Page {self.id!r}: related must be a list of strings")
        if self.arch and self.arch not in KNOWN_ARCHES:
            errs.append(f"Page {self.id!r}: unknown arch {self.arch!r}")

        if self.type == "source":
            if self.source_kind and self.source_kind not in SOURCE_KINDS:
                errs.append(f"Page {self.id!r}: invalid source_kind {self.source_kind!r}")

        if self.confidence == "measured":
            if not isinstance(self.performance_claims, list) or len(self.performance_claims) == 0:
                errs.append(
                    f"Page {self.id!r}: confidence='measured' requires "
                    f"performance_claims list with env/dtype/shape/metric/value/source_id"
                )
            else:
                for i, claim in enumerate(self.performance_claims):
                    if not isinstance(claim, dict):
                        errs.append(f"Page {self.id!r}: performance_claims[{i}] must be a dict")
                        continue
                    for field in ("env", "gpu", "dtype", "shape", "metric", "value", "source_id"):
                        if field not in claim:
                            errs.append(
                                f"Page {self.id!r}: performance_claims[{i}] missing "
                                f"required field {field!r}"
                            )
        return errs


@dataclass
class Manifest:
    """Pack manifest tying together pages, sources, and data."""
    schema_version: int = SCHEMA_VERSION
    pack_id: str = ""
    classification: str = "internal"
    page_dir: str = "wiki"
    source_dir: str = "sources"
    data_dir: str = "data"
    pages: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    aliases: dict[str, list[str]] = field(default_factory=dict)

    def validate(self) -> list[str]:
        errs = []
        if self.schema_version != 1:
            errs.append(f"Manifest: schema_version must be 1, got {self.schema_version}")
        if self.classification not in CLASSIFICATIONS:
            errs.append(f"Manifest {self.pack_id!r}: invalid classification {self.classification!r}")
        if not self.pack_id or not isinstance(self.pack_id, str):
            errs.append("Manifest: missing pack_id")
        if not isinstance(self.pages, list):
            errs.append("Manifest: pages must be a list")
        if not isinstance(self.sources, list):
            errs.append("Manifest: sources must be a list")
        if not isinstance(self.aliases, dict):
            errs.append("Manifest: aliases must be a dict")
        return errs


# -- ID safety -------------------------------------------------------

_ID_RE = re.compile(r'^[a-z0-9][a-z0-9._-]*$', re.IGNORECASE)

def is_safe_id(id_str: str) -> bool:
    """Reject IDs with path traversal, spaces, or other unsafe chars."""
    if not id_str or not isinstance(id_str, str):
        return False
    if len(id_str) > 256:
        return False
    if any(c in id_str for c in ('/', '\\', '..', ':', '\x00')):
        return False
    return bool(_ID_RE.match(id_str))


# -- frontmatter parser ----------------------------------------------

_FRONTMATTER_RE = re.compile(
    r'^---\s*\r?\n(.*?)\r?\n---\s*\r?\n', re.DOTALL
)


def parse_frontmatter(raw_text: str) -> tuple[dict[str, Any], str]:
    """
    Parse YAML-style frontmatter that uses ONLY the JSON object subset.
    """
    m = _FRONTMATTER_RE.match(raw_text)
    if not m:
        return {}, raw_text
    yaml_text = m.group(1)
    start, end = m.span()
    body = raw_text[end:]
    try:
        meta = json.loads(yaml_text)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Frontmatter is not valid JSON between --- fences: {e}. "
            f"Use JSON object syntax only (double-quoted strings, true/false/null, no trailing commas)."
        ) from e
    if not isinstance(meta, dict):
        raise ValueError("Frontmatter must be a JSON object (dict), not a list or scalar.")
    return meta, body


def render_frontmatter(meta: dict[str, Any], body: str) -> str:
    """Render a page as frontmatter + body markdown."""
    fm = json.dumps(meta, indent=2, ensure_ascii=False)
    return f"---\n{fm}\n---\n{body}"


# -- page I/O --------------------------------------------------------

_REQUIRED_PAGE_META_KEYS = frozenset({
    "id", "title", "type", "classification", "confidence",
    "tags", "ip_blocks", "sources", "related",
})


def _is_symlink_or_reparse(path: Path) -> bool:
    """Check if a path is a symlink or Windows reparse point."""
    try:
        if path.is_symlink():
            return True
        # A path that does not exist yet is not a reparse point. Treating the
        # absent case as "suspicious" would block installing into a fresh
        # target directory, which is the normal first install.
        st = path.stat()
        if hasattr(st, 'st_file_attributes') and (st.st_file_attributes & 0x400):
            return True
    except FileNotFoundError:
        return False
    except OSError:
        # A path we cannot stat for any other reason stays refused: that is
        # the conservative direction for a containment check.
        return True
    return False


# Public alias
is_symlink_or_reparse = _is_symlink_or_reparse


def load_page(file_path: str | Path) -> Page:
    """Load a single page from a .md file."""
    path = Path(file_path)
    if _is_symlink_or_reparse(path):
        raise ValueError(f"Symlink/reparse point rejected: {path}")
    raw = path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(raw)

    missing = [k for k in _REQUIRED_PAGE_META_KEYS if k not in meta]
    if missing:
        raise ValueError(
            f"{path}: missing required frontmatter key(s): {', '.join(sorted(missing))}"
        )

    for list_key in ("tags", "ip_blocks", "sources", "related"):
        val = meta.get(list_key)
        if not isinstance(val, list):
            raise ValueError(
                f"{path}: {list_key} must be a JSON array of strings, got {type(val).__name__}"
            )
        for item in val:
            if not isinstance(item, str):
                raise ValueError(
                    f"{path}: {list_key} must contain only strings, got {type(item).__name__}"
                )

    for str_key in ("id", "title", "type", "classification", "confidence"):
        val = meta.get(str_key)
        if not isinstance(val, str):
            raise ValueError(
                f"{path}: {str_key} must be a string, got {type(val).__name__}"
            )

    abs_path = str(path.resolve())

    page = Page(
        id=meta["id"],
        title=meta["title"],
        type=meta["type"],
        classification=meta["classification"],
        confidence=meta["confidence"],
        tags=meta["tags"],
        ip_blocks=meta["ip_blocks"],
        sources=meta["sources"],
        related=meta["related"],
        arch=meta.get("arch", ""),
        source_kind=meta.get("source_kind", meta.get("kind", "")),
        source_locator=meta.get("source_locator", meta.get("locator", "")),
        source_version=meta.get("source_version", meta.get("version", "")),
        performance_claims=meta.get("performance_claims", []),
        body=str(body),
        file_path=abs_path,
    )

    errs = page.validate()
    if errs:
        raise ValueError(f"{path}: " + "; ".join(errs))
    return page


def _infer_arch_from_path(file_path: str | Path, wiki_dir: str | Path) -> str:
    """Infer the arch from a page's location under wiki/<arch>/."""
    try:
        rel = Path(file_path).resolve().relative_to(Path(wiki_dir).resolve())
        parts = rel.parts
        if len(parts) >= 1 and parts[0] in KNOWN_ARCHES:
            return parts[0]
    except (ValueError, OSError):
        pass
    return ""


def load_pages_from_wiki(wiki_dir: str | Path) -> list[Page]:
    """Load all .md pages from a wiki directory, walking arch subdirectories."""
    pages = []
    d = Path(wiki_dir)
    if not d.is_dir():
        return pages
    if _is_symlink_or_reparse(d):
        raise ValueError(f"Wiki directory is a symlink/reparse point: {d}")

    # Walk supported architecture subdirectories (including mi300 and mi350)
    for arch_dir in sorted(d.iterdir()):
        if not arch_dir.is_dir():
            continue
        if arch_dir.name not in KNOWN_ARCHES:
            continue
        if _is_symlink_or_reparse(arch_dir):
            raise ValueError(f"Arch directory is a symlink/reparse point: {arch_dir}")

        for f in sorted(arch_dir.glob("*.md")):
            try:
                page = load_page(f)
                # Validate arch field matches directory
                inferred = _infer_arch_from_path(f, d)
                if inferred and page.arch and page.arch != inferred:
                    raise ValueError(
                        f"{f}: page arch={page.arch!r} but file is under wiki/{inferred}/"
                    )
                # If page has no arch field but is in a known arch dir, fill it in
                if not page.arch and inferred:
                    page.arch = inferred
                pages.append(page)
            except (ValueError, json.JSONDecodeError, KeyError) as e:
                raise type(e)(f"{f}: {e}") from e

    return pages


# Legacy alias for backward compatibility
load_pages_from_dir = load_pages_from_wiki


# -- path safety -----------------------------------------------------

def safe_resolve(root: str | Path, relative: str) -> Path:
    """
    Resolve *relative* against *root*, rejecting traversal escapes
    and symlink escapes.
    """
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError(f"Root is not a directory: {root}")
    if _is_symlink_or_reparse(root):
        raise ValueError(f"Root is a symlink/reparse point: {root}")

    rel_path = relative.replace("\\", "/")
    if rel_path.startswith("/") or (len(rel_path) >= 2 and rel_path[1] == ':'):
        raise ValueError(
            f"Absolute path rejected: {relative!r}. Use a relative path within the root."
        )

    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        raise ValueError(
            f"Path traversal rejected: {relative!r} escapes root {root}"
        )

    parts = candidate.relative_to(root).parts
    walked = root
    for part in parts:
        walked = walked / part
        if _is_symlink_or_reparse(walked):
            resolved_link = walked.resolve()
            try:
                resolved_link.relative_to(root)
            except ValueError:
                raise ValueError(
                    f"Symlink escape rejected: {walked} -> {resolved_link}"
                )
    return candidate


# -- pack loading (single pack, validated, used by ALL CLIs) --------

@dataclass
class Pack:
    """A validated pack with its root, manifest, pages, sources, and PMC data."""
    root: Path
    manifest: Manifest
    pages: dict[str, Page]     # id -> Page
    sources: dict[str, Page]   # id -> Page (source-type pages)
    pmc_data: dict | None
    alias_map: dict[str, list[str]]


def _validate_dir_path(value: str, field_name: str) -> None:
    """Reject directory paths that escape containment."""
    clean = value.replace("\\", "/")
    if clean.startswith("/"):
        raise ValueError(f"Manifest {field_name} must be relative, got absolute: {value!r}")
    if ".." in clean.split("/"):
        raise ValueError(f"Manifest {field_name} contains '..' traversal: {value!r}")
    if len(clean) >= 2 and clean[1] == ":":
        raise ValueError(f"Manifest {field_name} must be relative, got drive-relative: {value!r}")


def load_pack(root: str | Path) -> Pack:
    """
    Load and validate a complete pack from its root directory.
    This is the central loading function used by all CLI tools.
    Pages are loaded from wiki/<arch>/ subdirectories.
    """
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError(f"Pack root not found: {root}")
    if _is_symlink_or_reparse(root):
        raise ValueError(f"Pack root is a symlink/reparse point: {root}")

    manifest = load_manifest(root)
    manifest_errs = manifest.validate()
    if manifest_errs:
        raise ValueError(f"Manifest validation failed: {'; '.join(manifest_errs)}")

    _validate_dir_path(manifest.page_dir, "page_dir")
    _validate_dir_path(manifest.data_dir, "data_dir")
    _validate_dir_path(manifest.source_dir, "source_dir")

    # Enforce manifest.sources has no duplicates
    if len(manifest.sources) != len(set(manifest.sources)):
        raise ValueError(
            "Manifest sources contains duplicate values"
        )

    pages: dict[str, Page] = {}
    sources: dict[str, Page] = {}

    wiki_dir = root / manifest.page_dir
    if not wiki_dir.is_dir():
        raise ValueError(f"Page directory not found: {wiki_dir}")

    loaded_pages = load_pages_from_wiki(wiki_dir)
    seen_ids: set[str] = set()

    for page in loaded_pages:
        if not is_safe_id(page.id):
            raise ValueError(f"Unsafe page ID: {page.id!r} at {page.file_path}")

        if page.id in seen_ids:
            raise ValueError(
                f"Duplicate page ID {page.id!r}: "
                f"{page.file_path} vs existing page"
            )
        seen_ids.add(page.id)

        # Arch field must match directory location
        inferred = _infer_arch_from_path(page.file_path, wiki_dir)
        if inferred and page.arch != inferred:
            raise ValueError(
                f"Page {page.id!r}: arch field={page.arch!r} but file is under "
                f"wiki/{inferred}/"
            )

        pages[page.id] = page
        if page.type == "source":
            sources[page.id] = page

    # Verify manifest page list matches actual pages
    manifest_page_set = set(manifest.pages)
    actual_page_set = set(pages.keys())
    missing_from_disk = manifest_page_set - actual_page_set
    missing_from_manifest = actual_page_set - manifest_page_set
    if missing_from_disk:
        raise ValueError(
            f"Manifest lists pages not found on disk: {sorted(missing_from_disk)}"
        )
    if missing_from_manifest:
        raise ValueError(
            f"Pages on disk not listed in manifest: {sorted(missing_from_manifest)}"
        )

    # Verify manifest.sources matches actual type=source page IDs
    manifest_source_set = set(manifest.sources)
    actual_source_set = set(sources.keys())
    if manifest_source_set != actual_source_set:
        extra_in_manifest = sorted(manifest_source_set - actual_source_set)
        extra_actual = sorted(actual_source_set - manifest_source_set)
        msgs = []
        if extra_in_manifest:
            msgs.append(f"manifest lists source IDs not found as type=source pages: {extra_in_manifest}")
        if extra_actual:
            msgs.append(f"source pages not listed in manifest.sources: {extra_actual}")
        raise ValueError("Manifest sources mismatch: " + "; ".join(msgs))

    # Cross-reference validation
    for page in pages.values():
        for src_id in page.sources:
            if src_id not in pages:
                raise ValueError(
                    f"Page {page.id!r} references source {src_id!r} which does not exist"
                )
            if src_id not in sources:
                raise ValueError(
                    f"Page {page.id!r} references {src_id!r} as a source, "
                    f"but {src_id!r} is type={pages[src_id].type!r}, not type=source"
                )
        for rel_id in page.related:
            if rel_id not in pages:
                raise ValueError(
                    f"Page {page.id!r} references related page {rel_id!r} which does not exist"
                )

    for page in pages.values():
        if page.confidence == "cross-checked":
            if len(page.sources) < 2:
                raise ValueError(
                    f"Page {page.id!r}: confidence='cross-checked' requires "
                    f">=2 distinct source references, got {len(page.sources)}"
                )

    for src in sources.values():
        if not src.source_locator:
            raise ValueError(f"Source page {src.id!r}: missing locator field")
        if not src.source_version:
            raise ValueError(f"Source page {src.id!r}: missing version field")
        if src.source_kind and src.source_kind not in SOURCE_KINDS:
            raise ValueError(f"Source page {src.id!r}: invalid kind {src.source_kind!r}")

    # Load PMC data
    pmc_data = None
    pmc_path = root / manifest.data_dir / "pmc.json"
    if pmc_path.is_file():
        pmc_data = json.loads(pmc_path.read_text(encoding="utf-8"))
        _validate_pmc_inline(pmc_data, str(pmc_path), pages)

    alias_map = load_alias_map(manifest.aliases)

    return Pack(
        root=root,
        manifest=manifest,
        pages=pages,
        sources=sources,
        pmc_data=pmc_data,
        alias_map=alias_map,
    )


# -- index & lexical search ------------------------------------------

@dataclass
class Index:
    """In-memory index for lexical tag/IP/arch-boosted search."""
    pages: list[Page] = field(default_factory=list)
    alias_map: dict[str, list[str]] = field(default_factory=dict)

    def add_page(self, page: Page):
        self.pages.append(page)

    def _expand_query(self, query: str) -> str:
        terms = query.lower().split()
        expanded = []
        for t in terms:
            expanded.append(t)
            if t in self.alias_map:
                for alt in self.alias_map[t]:
                    expanded.append(alt.lower())
        return " ".join(expanded)

    def search(
        self,
        query: str = "",
        *,
        ip: Optional[str] = None,
        symptom: Optional[str] = None,
        page_type: Optional[str] = None,
        tag: Optional[str] = None,
        arch: Optional[str] = None,
        classification: Optional[str] = None,
        limit: int = 20,
        show_all: bool = False,
    ) -> list[Page]:
        """
        Lexical search with optional filters.

        --arch: filter by arch field (exact match, e.g. "mi400", "common").
                Use "common" to get arch-neutral pages only.
        """
        if limit < 1:
            raise ValueError(f"limit must be positive, got {limit}")

        has_filter = bool(query or ip or symptom or page_type or tag or arch)
        show_all_requested = show_all and not has_filter

        results: list[tuple[Page, float]] = []
        query_lower = query.lower() if query else ""
        ip_lower = ip.lower() if ip else ""
        symptom_lower = symptom.lower() if symptom else ""

        expanded_query = self._expand_query(query) if query else ""

        for page in self.pages:
            if classification is not None and page.classification != classification:
                continue
            if page_type and page.type != page_type:
                continue
            if tag and tag not in page.tags:
                continue
            if arch and page.arch != arch:
                continue

            if ip_lower:
                matched_ip = False
                for ipb in page.ip_blocks:
                    if ipb.lower() == ip_lower:
                        matched_ip = True
                        break
                if not matched_ip:
                    continue

            if symptom_lower:
                text = (page.title + " " + page.body).lower()
                if symptom_lower not in text:
                    continue

            if show_all_requested:
                results.append((page, 0.0))
                continue
            elif not has_filter:
                continue

            score = 0.0
            text = (page.title + " " + page.body + " " + " ".join(page.tags)).lower()

            if query_lower:
                terms = expanded_query.split()
                for t in terms:
                    score += text.count(t)
                if score == 0:
                    continue

            if ip_lower:
                score += 5.0
            if symptom_lower:
                score += 3.0
            if tag:
                score += 2.0

            results.append((page, score))

        results.sort(key=lambda x: (-x[1], x[0].id))
        return [p for p, _ in results[:limit]]


def build_index_from_pack(pack_root: str | Path) -> Index:
    """Build an index from a single pack root."""
    pack = load_pack(pack_root)
    idx = Index(alias_map=pack.alias_map)
    for page in pack.pages.values():
        idx.add_page(page)
    return idx


# Legacy alias for backward compatibility
def build_index_from_dirs(public_root: str | Path, private_root: Optional[str | Path] = None) -> Index:
    """Build index from a single pack root. The private_root parameter is ignored (legacy)."""
    return build_index_from_pack(public_root)


# -- manifest I/O ----------------------------------------------------

_REQUIRED_MANIFEST_KEYS = frozenset({
    "schema_version", "pack_id", "classification",
    "pages", "sources",
})


def load_manifest(dir_path: str | Path) -> Manifest:
    """Load data/manifest.json from a pack root."""
    path = Path(dir_path) / "data" / "manifest.json"
    if not path.is_file():
        raise FileNotFoundError(f"No manifest at {path}")
    raw = path.read_text(encoding="utf-8")
    data = json.loads(raw)

    missing = [k for k in _REQUIRED_MANIFEST_KEYS if k not in data]
    if missing:
        raise ValueError(
            f"Manifest missing required key(s): {', '.join(sorted(missing))}"
        )

    sv = data.get("schema_version")
    if type(sv) is not int or sv != 1:
        raise ValueError(
            f"Manifest schema_version must be integer 1, got {sv!r} (type={type(sv).__name__})"
        )

    if not isinstance(data.get("pack_id"), str):
        raise ValueError("Manifest pack_id must be a string")
    if data.get("classification") not in CLASSIFICATIONS:
        raise ValueError(
            f"Manifest classification must be one of {sorted(CLASSIFICATIONS)}, "
            f"got {data.get('classification')!r}"
        )
    if not isinstance(data.get("pages"), list):
        raise ValueError("Manifest pages must be a list")
    if not isinstance(data.get("sources"), list):
        raise ValueError("Manifest sources must be a list")

    return Manifest(
        schema_version=sv,
        pack_id=data["pack_id"],
        classification=data["classification"],
        page_dir=data.get("page_dir", "wiki"),
        source_dir=data.get("source_dir", "sources"),
        data_dir=data.get("data_dir", "data"),
        pages=data["pages"],
        sources=data["sources"],
        aliases=data.get("aliases", {}),
    )


def save_manifest(manifest: Manifest, dir_path: str | Path):
    """Write data/manifest.json to a pack root."""
    d = Path(dir_path) / "data"
    d.mkdir(parents=True, exist_ok=True)
    path = d / "manifest.json"
    payload = {
        "schema_version": manifest.schema_version,
        "pack_id": manifest.pack_id,
        "classification": manifest.classification,
        "page_dir": manifest.page_dir,
        "source_dir": manifest.source_dir,
        "data_dir": manifest.data_dir,
        "pages": sorted(manifest.pages),
        "sources": sorted(manifest.sources),
        "aliases": manifest.aliases,
    }
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


# -- PMC validation ------------------------------------------------

def _validate_pmc_inline(pmc_data: dict, source_path: str,
                          all_pages: dict[str, Page]) -> None:
    """Validate pmc.json during pack load. Raises ValueError on failure."""
    if "blocks" not in pmc_data:
        raise ValueError(f"{source_path}: missing 'blocks' key")

    block_ids: set[str] = set()
    counter_ids: set[str] = set()

    for block in pmc_data.get("blocks", []):
        bid = block.get("id")
        if not bid:
            raise ValueError(f"{source_path}: block missing id")
        if bid in block_ids:
            raise ValueError(f"{source_path}: duplicate block id {bid!r}")
        block_ids.add(bid)

        if "record_kind" not in block:
            raise ValueError(
                f"{source_path}: block {bid!r}: missing required 'record_kind' field"
            )
        rk = block.get("record_kind")
        if rk not in RECORD_KINDS:
            raise ValueError(
                f"{source_path}: block {bid!r}: invalid record_kind {rk!r}"
            )

        budget = block.get("register_budget")
        if budget is not None and not isinstance(budget, int):
            raise ValueError(f"{source_path}: block {bid}: register_budget must be int")
        if budget is not None and budget < 0:
            raise ValueError(f"{source_path}: block {bid}: register_budget must be non-negative")

        block_binding = block.get("binding_status", "unknown")
        if block_binding not in BINDING_STATUSES:
            raise ValueError(f"{source_path}: block {bid}: invalid binding_status {block_binding!r}")

        for ctr in block.get("counters", []):
            cid = ctr.get("id")
            if not cid:
                raise ValueError(f"{source_path}: counter missing id in block {bid}")
            if cid in counter_ids:
                raise ValueError(f"{source_path}: duplicate counter id {cid!r} across blocks")
            counter_ids.add(cid)

            if "record_kind" not in ctr:
                raise ValueError(
                    f"{source_path}: counter {cid!r}: missing required 'record_kind' field"
                )

            binding = ctr.get("binding_status", "unknown")
            if binding == "unbound":
                if ctr.get("event_name") is not None:
                    raise ValueError(
                        f"{source_path}: counter {cid!r}: "
                        f"binding_status=unbound but event_name is not null"
                    )
            elif binding == "bound":
                if ctr.get("event_name") is None:
                    raise ValueError(
                        f"{source_path}: counter {cid!r}: "
                        f"binding_status=bound but event_name is null"
                    )

            if binding not in BINDING_STATUSES:
                raise ValueError(f"{source_path}: counter {cid!r}: invalid binding_status {binding!r}")

            for src_ref in ctr.get("source_refs", []):
                if src_ref not in all_pages:
                    raise ValueError(
                        f"{source_path}: counter {cid!r}: source_ref {src_ref!r} not found"
                    )
                if all_pages[src_ref].type != "source":
                    raise ValueError(
                        f"{source_path}: counter {cid!r}: source_ref {src_ref!r} "
                        f"targets {all_pages[src_ref].type!r} page, not type=source"
                    )

            if "raw_units" in ctr:
                if ctr["raw_units"] is not None and not isinstance(ctr["raw_units"], str):
                    raise ValueError(
                        f"{source_path}: counter {cid!r}: raw_units must be string or null"
                    )
            if "aggregation_scope" in ctr:
                if ctr["aggregation_scope"] is not None and not isinstance(ctr["aggregation_scope"], str):
                    raise ValueError(
                        f"{source_path}: counter {cid!r}: aggregation_scope must be string or null"
                    )

    dm_ids: set[str] = set()
    for dm in pmc_data.get("derived_metrics", []):
        dmid = dm.get("id")
        if not dmid:
            raise ValueError(f"{source_path}: derived_metric missing id")
        if dmid in dm_ids:
            raise ValueError(f"{source_path}: duplicate derived metric id {dmid!r}")
        dm_ids.add(dmid)

        if "record_kind" not in dm:
            raise ValueError(
                f"{source_path}: derived_metric {dmid!r}: missing required 'record_kind' field"
            )

        for cr in dm.get("counters_required", []):
            if cr not in counter_ids:
                raise ValueError(
                    f"{source_path}: derived metric {dmid!r}: "
                    f"references unknown counter {cr!r}"
                )


# -- Legacy stubs (for backward compatibility with tests) -----------

# These are no-ops in the single-pack model but kept so existing import
# statements don't break.

PRIVATE_AREA_NAMES: tuple[str, ...] = ()
DEFAULT_PRIVATE_SUBDIR = ""


def is_private_path(public_root, path) -> bool:
    return False


def private_area_roots(public_root) -> list:
    return []


def default_private_root(public_root) -> None:
    return None


def resolve_private_root(public_root, explicit=None, *, opted_in=False):
    return None


def validate_roots(public_root, private_root=None):
    """Always passes in the single-pack model."""
    pass


def check_public_release(root):
    """No longer needed in internal-only single-pack model."""
    return (True, [])


def use_utf8_stdio() -> None:
    """Force UTF-8 on stdout/stderr.

    The corpus contains characters the Windows locale codec (cp1252) cannot
    encode, so without this a console print raises UnicodeEncodeError and a
    parent capturing with ``text=True`` decodes nothing. Safe on POSIX, where
    the streams are already UTF-8.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
