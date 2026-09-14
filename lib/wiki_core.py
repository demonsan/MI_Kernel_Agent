"""
mi-kernel-wiki core library — stdlib-only, Python >=3.10.

Provides:
  - Frontmatter parsing (JSON object subset between --- fences)
  - Page/source/manifest model validation
  - Classification & controlled vocabulary
  - Index building and lexical (tag+IP-boosted) search
  - Path safety (traversal/symlink escape prevention)
  - Private/public pack management with root overlap enforcement
  - Validated pack loading used by ALL CLIs
  - Configurable alias maps (including Chinese query aliases)

No PyYAML: frontmatter is parsed via json.loads.
No network calls. No hardware execution.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Optional

# -- schema version --------------------------------------------------
SCHEMA_VERSION = 1

# -- controlled vocabularies -----------------------------------------

CLASSIFICATIONS = frozenset({"public", "private"})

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

# -- alias maps for query expansion ----------------------------------

# Default aliases: map from query term to expansion terms.
# Sources and individual packs may provide additional aliases
# via their manifest. This map is kept generic and public-safe.
DEFAULT_ALIAS_MAP: dict[str, list[str]] = {
    # Chinese → English concept aliases (public, generic)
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
    """A reference to a source document."""
    id: str
    classification: str = "public"    # public | private
    kind: str = "other"               # SOURCE_KINDS
    locator: str = ""                 # file path or URL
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
    classification: str = "public"
    confidence: str = "source-reported"
    tags: list[str] = field(default_factory=list)
    ip_blocks: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)        # source IDs
    related: list[str] = field(default_factory=list)        # page IDs
    # Optional fields for source-type pages
    source_kind: str = ""
    source_locator: str = ""
    source_version: str = ""
    # Benchmark claims (required when confidence=="measured")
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

        # Source-type pages: require locator and version, validate kind
        if self.type == "source":
            if self.source_kind and self.source_kind not in SOURCE_KINDS:
                errs.append(f"Page {self.id!r}: invalid source_kind {self.source_kind!r}")

        # measured confidence requires performance_claims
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
    classification: str = "public"
    page_dir: str = "wiki"
    source_dir: str = "sources"
    data_dir: str = "data"
    pages: list[str] = field(default_factory=list)      # page IDs
    sources: list[str] = field(default_factory=list)    # source IDs
    aliases: dict[str, list[str]] = field(default_factory=dict)  # pack-local aliases

    def validate(self) -> list[str]:
        errs = []
        if self.schema_version != 1:
            errs.append(f"Manifest: schema_version must be 1, got {self.schema_version}")
        if not isinstance(self.schema_version, int):
            errs.append(f"Manifest: schema_version must be an integer")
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
    # Reject anything that looks like a path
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

    The frontmatter block between --- fences MUST be valid JSON (object)
    because it is parsed with json.loads, not PyYAML. This is a
    deliberate design constraint documented throughout the project.

    Returns (metadata_dict, body_markdown).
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
            f"mi-kernel-wiki uses json.loads (not PyYAML); use JSON object syntax only "
            f"(double-quoted strings, true/false/null, no trailing commas)."
        ) from e
    if not isinstance(meta, dict):
        raise ValueError(
            "Frontmatter must be a JSON object (dict), not a list or scalar."
        )
    return meta, body


def render_frontmatter(meta: dict[str, Any], body: str) -> str:
    """Render a page as frontmatter + body markdown."""
    fm = json.dumps(meta, indent=2, ensure_ascii=False)
    return f"---\n{fm}\n---\n{body}"


# -- page I/O --------------------------------------------------------

# Required metadata keys every page frontmatter MUST contain
_REQUIRED_PAGE_META_KEYS = frozenset({
    "id", "title", "type", "classification", "confidence",
    "tags", "ip_blocks", "sources", "related",
})


def load_page(file_path: str | Path) -> Page:
    """Load a single page from a .md file.

    REQUIRES all mandatory metadata keys (id, title, type, classification,
    confidence, tags, ip_blocks, sources, related) to be present in frontmatter.
    Validates types: tags/ip_blocks/sources/related must be lists of strings.
    Preserves optional fields (architectures, steppings, notes, performance_claims).
    """
    path = Path(file_path)
    # Reject symlinks/reparse points for page loading
    if _is_symlink_or_reparse(path):
        raise ValueError(f"Symlink/reparse point rejected: {path}")
    raw = path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(raw)

    # -- enforce mandatory keys --
    missing = [k for k in _REQUIRED_PAGE_META_KEYS if k not in meta]
    if missing:
        raise ValueError(
            f"{path}: missing required frontmatter key(s): {', '.join(sorted(missing))}"
        )

    # -- validate types of list fields before constructing Page --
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

    # -- validate string fields --
    for str_key in ("id", "title", "type", "classification", "confidence"):
        val = meta.get(str_key)
        if not isinstance(val, str):
            raise ValueError(
                f"{path}: {str_key} must be a string, got {type(val).__name__}"
            )

    # Build Page, preserving optional fields not consumed by the constructor
    body_text = body
    body_text = str(body_text)  # ensure str

    # Compute file_path as relative to the resolved path's parent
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
        source_kind=meta.get("source_kind", meta.get("kind", "")),
        source_locator=meta.get("source_locator", meta.get("locator", "")),
        source_version=meta.get("source_version", meta.get("version", "")),
        performance_claims=meta.get("performance_claims", []),
        body=body_text,
        file_path=abs_path,
    )

    # Validate the page immediately on load
    errs = page.validate()
    if errs:
        raise ValueError(f"{path}: " + "; ".join(errs))
    return page


def load_pages_from_dir(dir_path: str | Path) -> list[Page]:
    """Load all .md pages from a directory (non-recursive, no symlinks)."""
    pages = []
    d = Path(dir_path)
    if not d.is_dir():
        return pages
    if _is_symlink_or_reparse(d):
        raise ValueError(f"Page directory is a symlink/reparse point: {d}")
    for f in sorted(d.glob("*.md")):
        try:
            page = load_page(f)
            pages.append(page)
        except (ValueError, json.JSONDecodeError, KeyError) as e:
            # Re-raise with file context
            raise type(e)(f"{f}: {e}") from e
    return pages


# -- path safety -----------------------------------------------------

def is_symlink_or_reparse(path: Path) -> bool:
    """Check if a path is a symlink or Windows reparse point (pre-resolve check)."""
    return path.is_symlink()

def _is_symlink_or_reparse(path: Path) -> bool:
    """Check if a path is a symlink or Windows reparse point."""
    # On Windows, is_symlink() detects both symlinks and junctions.
    # We also want to reject any reparse point that isn't a normal file/dir.
    try:
        if path.is_symlink():
            return True
        # On Windows, check for reparse points that are not symlinks
        import stat as _stat_mod
        st = path.stat()
        # FILE_ATTRIBUTE_REPARSE_POINT = 0x400
        if hasattr(st, 'st_file_attributes') and (st.st_file_attributes & 0x400):
            return True
    except OSError:
        return True  # can't stat = suspect
    return False


def safe_resolve(root: str | Path, relative: str) -> Path:
    """
    Resolve *relative* against *root*, rejecting traversal escapes
    and symlink escapes.

    Returns the resolved absolute Path, or raises ValueError.
    """
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError(f"Root is not a directory: {root}")
    if _is_symlink_or_reparse(root):
        raise ValueError(f"Root is a symlink/reparse point: {root}")

    # Reject absolute paths unless explicitly passing through (for internal use)
    rel_path = relative.replace("\\", "/")
    if rel_path.startswith("/") or (len(rel_path) >= 2 and rel_path[1] == ':'):
        raise ValueError(
            f"Absolute path rejected: {relative!r}. "
            f"Use a relative path within the root."
        )

    candidate = (root / relative).resolve()
    # Must stay inside root
    try:
        candidate.relative_to(root)
    except ValueError:
        raise ValueError(
            f"Path traversal rejected: {relative!r} escapes root {root}"
        )
    # No symlink component may leave root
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


# -- private containment areas ---------------------------------------
#
# A private knowledge pack MAY live inside the public repo, but only under
# one of these reserved top-level directory names. The name is the whole
# contract: everything under a private area is treated as private content
# by every publication path (release gate, installer allowlist, public
# index build, repo status), and is only ever RETURNED to a caller that
# explicitly opted in (--include-private / an explicit --rules PATH).
#
# The old rule was "the directories must be disjoint". That was a location
# rule, and it is the wrong invariant: it forbids a perfectly safe layout
# while guaranteeing nothing about what actually gets published. The
# invariant enforced here instead is containment + opt-in:
#   * private content is always identifiable by path,
#   * never published or returned by default,
#   * and a nested private root must announce itself via a reserved name
#     so that the deny rules below are static and testable.
PRIVATE_AREA_NAMES: tuple[str, ...] = ("knowledge-private",)

# Default in-repo private pack subdirectory (discoverable without env vars).
DEFAULT_PRIVATE_SUBDIR = PRIVATE_AREA_NAMES[0]


def _is_within(child: Path, parent: Path) -> bool:
    """True when *child* is *parent* or lives underneath it (no I/O beyond resolve)."""
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def private_area_roots(public_root: str | Path) -> list[Path]:
    """Return the reserved private-area directories that exist under *public_root*."""
    root = Path(public_root).resolve()
    return [root / name for name in PRIVATE_AREA_NAMES if (root / name).is_dir()]


def is_private_path(public_root: str | Path, path: str | Path) -> bool:
    """
    True when *path* lives inside a reserved private area of *public_root*.

    This is the single predicate every publication path uses to exclude
    private content. It is purely lexical (after resolve), so it works for
    paths that do not exist yet — e.g. installer allowlist entries.
    """
    root = Path(public_root).resolve()
    p = Path(path)
    p = p if p.is_absolute() else (root / p)
    try:
        p = p.resolve()
    except OSError:
        p = (root / Path(path)).absolute()
    for name in PRIVATE_AREA_NAMES:
        if _is_within(p, root / name):
            return True
    return False


def default_private_root(public_root: str | Path) -> Path | None:
    """
    Discover the in-repo private pack root, if one is present.

    Discovery is NOT opt-in: callers still have to ask for private content
    explicitly. This exists only so that `--include-private` works without
    requiring MI_KERNEL_KB_ROOT to be set on every machine.
    """
    root = Path(public_root).resolve()
    for name in PRIVATE_AREA_NAMES:
        candidate = root / name
        if candidate.is_dir() and (candidate / "data" / "manifest.json").is_file():
            return candidate
    return None


def resolve_private_root(
    public_root: str | Path,
    explicit: str | Path | None = None,
    *,
    opted_in: bool,
) -> Path | None:
    """
    Resolve which private root to load, honouring the opt-in boundary.

    Precedence when *opted_in*: explicit path > MI_KERNEL_KB_ROOT > in-repo
    default. Without *opted_in* this always returns None — neither the env
    var nor the in-repo default can pull private content into a result.
    """
    if not opted_in:
        return None
    if explicit:
        return Path(explicit)
    env = os.environ.get("MI_KERNEL_KB_ROOT")
    if env:
        return Path(env)
    return default_private_root(public_root)


def validate_roots(public_root: Path, private_root: Path | None) -> None:
    """
    Validate root paths under the containment + opt-in model.

    Accepted:
      - disjoint public/private roots (the classic two-repo layout);
      - a private root nested inside the public root, provided it lives
        under a reserved private area (see PRIVATE_AREA_NAMES).

    Rejected:
      - identical roots (nothing could distinguish public from private);
      - a public root nested inside the private root (the public tree would
        then be unclassifiable, and the release gate meaningless);
      - a private root nested inside the public root at an UNRESERVED path,
        e.g. directly over wiki/ or data/, where public loaders and the
        release gate would sweep it up silently.
    """
    if private_root is None:
        return
    pub = Path(public_root).resolve()
    priv = Path(private_root).resolve()

    if pub == priv:
        raise ValueError(
            f"Public and private roots are identical: {pub}\n"
            f"They must be separate directories."
        )

    # Public inside private is always wrong.
    if _is_within(pub, priv):
        raise ValueError(
            f"Public root is inside private root: {pub}\n"
            f"The public tree must not be nested under a private pack."
        )

    # Private inside public is allowed ONLY in a reserved, deny-listed area.
    if _is_within(priv, pub):
        rel = priv.relative_to(pub)
        if not is_private_path(pub, priv):
            raise ValueError(
                f"Private root is inside public root at {rel.as_posix()!r}, which is "
                f"not a recognized private area.\n"
                f"A nested private pack must live under one of: "
                f"{', '.join(PRIVATE_AREA_NAMES)} — that name is what keeps it out "
                f"of the release gate, the installer allowlist, and the public index."
            )


# -- pack loading (validated, used by ALL CLIs) ----------------------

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
    """Reject directory paths that escape containment: absolute, '..', drive-relative."""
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

    Raises ValueError on any validation failure.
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

    # Reject page_dir / data_dir escape BEFORE reading anything
    _validate_dir_path(manifest.page_dir, "page_dir")
    _validate_dir_path(manifest.data_dir, "data_dir")
    _validate_dir_path(manifest.source_dir, "source_dir")

    # A public pack may not point any of its content dirs into a private area.
    if manifest.classification == "public":
        for _field, _value in (
            ("page_dir", manifest.page_dir),
            ("data_dir", manifest.data_dir),
            ("source_dir", manifest.source_dir),
        ):
            if is_private_path(root, root / _value):
                raise ValueError(
                    f"Public manifest {_field}={_value!r} points into a private area; "
                    f"public packs must not read private content."
                )

    # Enforce manifest.sources has no duplicates
    if len(manifest.sources) != len(set(manifest.sources)):
        raise ValueError(
            "Manifest sources contains duplicate values"
        )

    # Enforce classification: manifest classification must match page classifications
    pages: dict[str, Page] = {}
    sources: dict[str, Page] = {}

    wiki_dir = root / manifest.page_dir
    if not wiki_dir.is_dir():
        raise ValueError(f"Page directory not found: {wiki_dir}")

    loaded_pages = load_pages_from_dir(wiki_dir)
    seen_ids: set[str] = set()

    for page in loaded_pages:
        # Validate safe ID
        if not is_safe_id(page.id):
            raise ValueError(f"Unsafe page ID: {page.id!r} at {page.file_path}")

        # Duplicate ID detection (within same pack)
        if page.id in seen_ids:
            raise ValueError(
                f"Duplicate page ID {page.id!r}: "
                f"{page.file_path} vs existing page"
            )
        seen_ids.add(page.id)

        # Classification must match manifest classification
        if page.classification != manifest.classification:
            raise ValueError(
                f"Page {page.id!r} classification {page.classification!r} "
                f"does not match manifest classification {manifest.classification!r}"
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

    # Verify manifest.sources matches actual type=source page IDs exactly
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

    # Cross-reference validation: all source references must point to type=source pages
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

    # cross-checked confidence: require >=2 distinct source references
    for page in pages.values():
        if page.confidence == "cross-checked":
            if len(page.sources) < 2:
                raise ValueError(
                    f"Page {page.id!r}: confidence='cross-checked' requires "
                    f">=2 distinct source references, got {len(page.sources)}"
                )

    # Source-type pages: validate locator/version presence
    for src in sources.values():
        if not src.source_locator:
            raise ValueError(
                f"Source page {src.id!r}: missing locator field"
            )
        if not src.source_version:
            raise ValueError(
                f"Source page {src.id!r}: missing version field"
            )
        if src.source_kind and src.source_kind not in SOURCE_KINDS:
            raise ValueError(
                f"Source page {src.id!r}: invalid kind {src.source_kind!r}"
            )

    # Load PMC data
    pmc_data = None
    pmc_path = root / manifest.data_dir / "pmc.json"
    if pmc_path.is_file():
        pmc_data = json.loads(pmc_path.read_text(encoding="utf-8"))
        _validate_pmc_inline(pmc_data, str(pmc_path), pages)

    # Load alias map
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
    """In-memory index for lexical tag/IP-boosted search."""
    pages: list[Page] = field(default_factory=list)
    alias_map: dict[str, list[str]] = field(default_factory=dict)

    def add_page(self, page: Page):
        self.pages.append(page)

    def _expand_query(self, query: str) -> str:
        """Expand query with alias mappings (case-insensitive)."""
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
        classification: Optional[str] = "public",
        limit: int = 20,
        show_all: bool = False,
    ) -> list[Page]:
        """
        Lexical search with optional filters. Scoring: term frequency in
        title+body+tags, with IP-block and tag-matching boosts.

        --ip: case-insensitive EXACT match on ip_blocks (or defined aliases).
              NO substring matching (GL1 must not match GL10).

        --symptom: meaningful substring filter on body+title. If no matches,
                   returns [].

        Empty query with no filters returns [] (no dump of entire corpus).
        An explicit --all flag (or empty query with no filtering intent)
        can list everything, but plain "" returns [].
        """
        # Validate limit
        if limit < 1:
            raise ValueError(f"limit must be positive, got {limit}")

        # Determine if any filter is active
        has_filter = bool(query or ip or symptom or page_type or tag)
        show_all_requested = show_all and not has_filter

        results: list[tuple[Page, float]] = []
        query_lower = query.lower() if query else ""
        ip_lower = ip.lower() if ip else ""
        symptom_lower = symptom.lower() if symptom else ""

        # Expand query with aliases
        expanded_query = self._expand_query(query) if query else ""

        for page in self.pages:
            if classification is not None and page.classification != classification:
                continue
            if page_type and page.type != page_type:
                continue
            if tag and tag not in page.tags:
                continue

            # IP filtering: case-insensitive EXACT match only
            if ip_lower:
                matched_ip = False
                for ipb in page.ip_blocks:
                    if ipb.lower() == ip_lower:
                        matched_ip = True
                        break
                if not matched_ip:
                    continue

            # Symptom: meaningful substring filter
            if symptom_lower:
                text = (page.title + " " + page.body).lower()
                if symptom_lower not in text:
                    continue

            if show_all_requested:
                # --all flag: include all matching pages even with no query
                results.append((page, 0.0))
                continue
            elif not has_filter:
                # No filter at all → return [] (do not dump entire corpus)
                continue

            score = 0.0
            text = (page.title + " " + page.body + " " + " ".join(page.tags)).lower()

            if query_lower:
                # Term frequency with expanded terms
                terms = expanded_query.split()
                for t in terms:
                    score += text.count(t)
                # Only include if at least one term matched
                if score == 0:
                    continue

            # IP exact match boost (already filtered, so this is always true)
            if ip_lower:
                score += 5.0

            # Symptom boost (already filtered)
            if symptom_lower:
                score += 3.0

            # Tag exact match boost
            if tag:
                score += 2.0

            results.append((page, score))

        # Sort by score descending, then by id
        results.sort(key=lambda x: (-x[1], x[0].id))
        return [p for p, _ in results[:limit]]


def build_index_from_dirs(
    public_root: str | Path,
    private_root: Optional[str | Path] = None,
) -> Index:
    """
    Build an index from public (and optionally private) page dirs.
    Uses validated pack loading with duplicate detection across packs.
    """
    public_root = Path(public_root).resolve()
    private_root = Path(private_root).resolve() if private_root else None

    validate_roots(public_root, private_root)

    public_pack = load_pack(public_root)
    idx = Index(alias_map=public_pack.alias_map)

    for page in public_pack.pages.values():
        # Belt and braces: the public pack's page dir must never reach into a
        # reserved private area (e.g. via a manifest page_dir pointing there).
        if is_private_path(public_root, page.file_path):
            raise ValueError(
                f"Public pack page {page.id!r} resolves inside a private area: "
                f"{page.file_path}. Public artifacts must not absorb private pages."
            )
        idx.add_page(page)

    if private_root:
        private_pack = load_pack(private_root)
        # Merge alias maps
        for k, v in private_pack.alias_map.items():
            if k in idx.alias_map:
                idx.alias_map[k] = idx.alias_map[k] + [x for x in v if x not in idx.alias_map[k]]
            else:
                idx.alias_map[k] = list(v)
        # Detect duplicate IDs across packs
        for pid, page in private_pack.pages.items():
            if pid in public_pack.pages:
                raise ValueError(
                    f"Duplicate page ID {pid!r} across public and private packs. "
                    f"Private pack must not shadow public IDs."
                )
            idx.add_page(page)

    return idx


# -- manifest I/O ----------------------------------------------------

# Required manifest keys (must be present in data/manifest.json)
_REQUIRED_MANIFEST_KEYS = frozenset({
    "schema_version", "pack_id", "classification",
    "pages", "sources",
})


def load_manifest(dir_path: str | Path) -> Manifest:
    """Load data/manifest.json from a pack root.

    Validates schema_version is exactly integer 1 (rejects bool True/False
    since type(bool) is not int). Requires pack_id, classification, pages,
    sources to be present.
    """
    path = Path(dir_path) / "data" / "manifest.json"
    if not path.is_file():
        raise FileNotFoundError(f"No manifest at {path}")
    raw = path.read_text(encoding="utf-8")
    data = json.loads(raw)

    # Enforce required keys
    missing = [k for k in _REQUIRED_MANIFEST_KEYS if k not in data]
    if missing:
        raise ValueError(
            f"Manifest missing required key(s): {', '.join(sorted(missing))}"
        )

    # Validate schema_version is EXACTLY integer 1 (reject bool)
    sv = data.get("schema_version")
    if type(sv) is not int or sv != 1:
        raise ValueError(
            f"Manifest schema_version must be integer 1, got {sv!r} (type={type(sv).__name__})"
        )

    # Validate types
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


# -- public release gate ---------------------------------------------

def check_public_release(root: str | Path) -> tuple[bool, list[str]]:
    """
    Gate for public release: validate corpus, manifest, PMC data, and
    index; reject private data even in JSON, forbidden source docs
    (.pdf/.pptx/.docx/.xlsx case-insensitive), sensitive file paths,
    source symlinks. Never silently skip malformed wiki pages.

    Scans the local public working tree before release.
    Does NOT guarantee legal approval or DLP compliance.
    Returns (passed, list_of_issues).
    """
    issues: list[str] = []
    root = Path(root)
    wiki_dir = root / "wiki"

    # Reserved private areas are NOT part of the public release surface.
    # They are excluded from every scan below by path, so private pages,
    # private JSON, and private binary sources can coexist in the same
    # working tree without contaminating the public gate.
    def _skip(p: Path) -> bool:
        return is_private_path(root, p)

    # A private area must never be the public pack's own content dir.
    for _name in PRIVATE_AREA_NAMES:
        if _name in ("wiki", "data", "queries", "sources", "references",
                     "lib", "scripts", "tests"):  # pragma: no cover - guard
            issues.append(
                f"Misconfigured private area name collides with public dir: {_name}"
            )

    # Only check wiki pages (not SKILL.md, AGENTS.md, README.md, references/, etc.)
    if wiki_dir.is_dir():
        for md_file in wiki_dir.rglob("*.md"):
            if _skip(md_file):
                continue
            try:
                page = load_page(md_file)
                if page.classification == "private":
                    issues.append(
                        f"PRIVATE page in public release: {md_file.relative_to(root)}"
                    )
            except Exception as e:
                # Do NOT silently skip malformed wiki pages
                issues.append(
                    f"Malformed wiki page: {md_file.relative_to(root)}: {e}"
                )

    # Check JSON files for private classification markers
    for json_file in root.rglob("*.json"):
        if _skip(json_file):
            continue
        try:
            content = json_file.read_text(encoding="utf-8")
            data = json.loads(content)
            # Check classification field in data files
            if isinstance(data, dict):
                if data.get("classification") == "private":
                    issues.append(
                        f"Private classification in JSON: {json_file.relative_to(root)}"
                    )
                # Check search_index for private entries
                if "pages" in data:
                    for entry in data.get("pages", []):
                        if isinstance(entry, dict) and entry.get("classification") == "private":
                            issues.append(
                                f"Private entry in search index: {json_file.relative_to(root)} "
                                f"(entry: {entry.get('id', '?' )})"
                            )
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            issues.append(
                f"Invalid JSON in public release: {json_file.relative_to(root)}: {e}"
            )

    # Forbidden source document extensions (case-insensitive)
    forbidden_exts_lower = {".pdf", ".pptx", ".docx", ".xlsx", ".doc", ".ppt", ".xls",
                            ".zip", ".tar", ".gz", ".7z", ".rar"}

    for f in root.rglob("*"):
        if _skip(f):
            continue
        if f.is_symlink():
            issues.append(
                f"Symlink in public release: {f.relative_to(root)}"
            )
            continue
        if f.is_file():
            ext = f.suffix.lower()
            if ext in forbidden_exts_lower:
                issues.append(
                    f"Forbidden file in public release: {f.relative_to(root)}"
                )

    # Sensitive file paths
    sensitive_names = {".env", "secrets", "credentials", ".secrets",
                       ".credentials", "private_key", "id_rsa", ".npmrc"}
    for f in root.rglob("*"):
        if _skip(f):
            continue
        if f.is_file() and f.name.lower() in sensitive_names:
            issues.append(
                f"Sensitive file in public release: {f.relative_to(root)}"
            )

    # .git artifacts (but .git dir itself is OK, and .gitignore is a standard file)
    for git_ref in root.rglob(".git*"):
        if _skip(git_ref):
            continue
        if git_ref.is_dir() and git_ref.name == ".git":
            continue
        if git_ref.is_file():
            if git_ref.name not in (".gitignore", ".gitattributes"):
                issues.append(
                    f".git artifact in public release: {git_ref.relative_to(root)}"
                )

    # Validate the actual pack (only wiki pages + manifest)
    try:
        load_pack(root)
    except Exception as e:
        issues.append(f"Pack validation failed: {e}")

    return (len(issues) == 0, issues)


# -- inline PMC validation (used by load_pack) ---------------------------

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

        # Validate record_kind per block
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

            # Require record_kind on every counter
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

            # Source refs must resolve to actual source-type pages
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

            # Validate raw_units/aggregation data types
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

    # Check derived metrics
    dm_ids: set[str] = set()
    for dm in pmc_data.get("derived_metrics", []):
        dmid = dm.get("id")
        if not dmid:
            raise ValueError(f"{source_path}: derived_metric missing id")
        if dmid in dm_ids:
            raise ValueError(f"{source_path}: duplicate derived metric id {dmid!r}")
        dm_ids.add(dmid)

        # Require record_kind on derived metrics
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