#!/usr/bin/env python3
"""Index a pinned, local aiter checkout without running a GPU or fetching a PR.

Inputs: tracked paths from git ls-files and name-status git log, exported at the
same HEAD (see README). Output: machine-auditable rows and a family overview.
This is an inventory of *source candidates*, not proof a kernel is dispatched
or an Opus implementation already exists. Never run on confidential sources
without an approved private destination.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ARCH = ('gfx942', 'gfx950', 'gfx1250')
SUFFIX = {'.py', '.cu', '.cuh', '.h', '.hpp', '.cpp', '.hip', '.s', '.csv'}
PR = re.compile(r'\(#(\d+)\)')  # merge/commit subject, NOT any bare #NNN in prose
HEADER = re.compile(r'^__COMMIT__([0-9a-f]{40})`t(.*)$')
SECTION = ('attention', 'gemm', 'moe', 'normalization', 'quantization', 'communication',
           'sampling-topk', 'rope-position', 'convolution', 'fusion-activation',
           'cache-layout', 'other-kernel')


def category(name: str) -> str:
    n = name.lower()
    if 'topk_gating' in n:
        return 'sampling-topk'
    if any(x in n for x in ('attention', 'attn', '/mha', '/mla', '/fmha', '/pa_', 'mqa', 'gated_delta', 'gdr_', 'kda', 'hstu')):
        return 'attention'
    if any(x in n for x in ('/moe', '_moe', 'moe_', 'fmoe', 'expert', 'topk_gating')):
        return 'moe'
    if any(x in n for x in ('gemm', '/bmm', '_bmm', '/gmm', 'matmul', 'sytrd', 'f4gemm', 'f6gemm')):
        return 'gemm'
    if any(x in n for x in ('all_reduce', 'allreduce', 'reduce_scatter', 'allgather', '/comms', 'communication', 'mori')):
        return 'communication'
    if any(x in n for x in ('/norm', 'rmsnorm', 'groupnorm')):
        return 'normalization'
    if any(x in n for x in ('/quant', 'dequant')):
        return 'quantization'
    if any(x in n for x in ('/topk', 'sort', 'sample', 'gating')):
        return 'sampling-topk'
    if any(x in n for x in ('/rope', 'pos_encoding', 'rotary')):
        return 'rope-position'
    if any(x in n for x in ('/conv', 'convolution')):
        return 'convolution'
    if any(x in n for x in ('/fusion', '/fused', 'activation')):
        return 'fusion-activation'
    if any(x in n for x in ('/cache', 'kv_cache', 'layout', 'reshape')):
        return 'cache-layout'
    return 'other-kernel'


def backend(name: str) -> str:
    n = name.lower()
    if name.startswith('hsa/'):
        return 'ASM-registry'
    if '/opus' in n or '/opus_' in n or '_opus' in n:
        return 'Opus'
    if '/flydsl/' in n:
        return 'FlyDSL'
    if '/_gluon_kernels/' in n or '/gluon/' in n:
        return 'Gluon'
    if '/triton/' in n:
        return 'Triton'
    if '/ck_' in n or '/cktile' in n:
        return 'CK/CKTile'
    if '/asm_' in n or '/asm/' in n:
        return 'ASM-interface'
    return 'HIP/C++' if name.startswith('csrc/') else 'Python-dispatch'


def source_scope(name: str) -> str | None:
    n = name.lower()
    p = Path(name)
    if p.suffix not in SUFFIX:
        return None
    if n.startswith('hsa/'):
        return 'asm-config' if p.suffix == '.csv' else None
    if n.startswith('csrc/'):
        if p.suffix in {'.cu', '.hip'} and ('/kernels/' in n or '/opus_' in n or '/ck_' in n):
            return 'implementation-candidate'
        if p.suffix in {'.cu', '.hip'} and '/py_itfs_cu/' in n:
            return 'entry-dispatch'
        if p.suffix in {'.cuh', '.hpp', '.h'} and any(x in n for x in ('/kernels/', '/opus_', '/ck_')):
            return 'kernel-template-or-helper'
        if p.suffix == '.cu' and any(x in n for x in ('/opus_', '/mha_', '/mla_', '/moe_')):
            return 'implementation-candidate'
        return None
    if n.startswith('aiter/ops/'):
        if p.suffix != '.py' or p.name == '__init__.py':
            return None
        if '/kernels/' in n or '/_triton_kernels/' in n or '/_gluon_kernels/' in n:
            return 'implementation-candidate'
        if '/flydsl/' in n or '/opus/' in n or '/triton/' in n:
            return 'python-kernel-or-dispatch'
        if p.parent.as_posix() == 'aiter/ops':
            return 'public-dispatch'
    return None


def arches(name: str) -> tuple[str, str]:
    # Only path identity is strong enough for this *automatic* index. Generic
    # source may support multiple arches or none; inspect caller/guards later.
    tokens = set(re.findall(r'gfx(?:942|950|1250)', name.lower()))
    selected = [x for x in ARCH if x in tokens]
    return (','.join(selected) if selected else 'unresolved',
            'path-explicit' if selected else 'requires-dispatch-review')


def parse_history(path: Path):
    latest_pr = {}; introduced_pr = {}; latest_touch = {}; introduction = {}
    sha = subject = None
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        h = HEADER.match(line)
        if h:
            sha, subject = h.groups()
            continue
        if not sha or not line or '\t' not in line:
            continue
        status, name = line.split('\t', 1)
        if status not in ('A', 'M', 'D') or not name:
            continue
        if name not in latest_touch:
            latest_touch[name] = (sha, subject)
        pr = PR.findall(subject)
        if pr and name not in latest_pr:
            latest_pr[name] = (pr[-1], sha)
        if status == 'A':
            introduction[name] = (sha, subject)
            if pr:
                introduced_pr[name] = (pr[-1], sha)
            else:
                introduced_pr.pop(name, None)
    return latest_pr, introduced_pr, latest_touch, introduction


def group_key(path: str) -> str:
    parts = path.split('/')
    if parts[:1] == ['hsa'] and len(parts) > 3:
        return 'hsa/' + parts[2]
    if parts[:2] == ['csrc', 'kernels']:
        return 'csrc/kernels/' + (parts[2] if len(parts) > 3 else Path(path).stem)
    if parts[:2] == ['csrc', 'opus_gemm']:
        return 'csrc/opus_gemm/' + (parts[3] if len(parts) > 4 and parts[2] == 'include' else 'shared')
    if parts[:2] == ['csrc', 'opus_moe']:
        return 'csrc/opus_moe'
    if parts[:2] == ['aiter', 'ops']:
        if len(parts) >= 6 and parts[3] in ('_triton_kernels', '_gluon_kernels'):
            return '/'.join(parts[:6] if parts[4].startswith('gfx') else parts[:5])
        if len(parts) >= 5 and parts[2] == 'flydsl' and parts[3] == 'kernels':
            return '/'.join(parts[:5])
        return '/'.join(parts[:4]) if len(parts) >= 5 else '/'.join(parts[:-1]) + '/' + Path(path).stem
    return '/'.join(parts[:3])


def file_link(name):
    return f'[source](<../../../aiter/{name}>)'


def pr_link(number, sha):
    return f'[#{number}](https://github.com/ROCm/aiter/pull/{number})' if number else f'— (commit `{sha[:10]}`; no PR in subject)' if sha else '— (no local git history)'


def generate(aiter_root: Path, dest: Path, paths_file: Path, history_file: Path, commit: str):
    raw = [s for s in paths_file.read_text(encoding='utf-8-sig').splitlines() if s]
    latest_pr, origin_pr, latest_touch, introduction = parse_history(history_file)
    rows = []
    for name in raw:
        scope = source_scope(name)
        if not scope:
            continue
        arch, arch_evidence = arches(name)
        # A literal name anywhere in the source is merely a review hint: it
        # might occur in a comment, a negative gate or a fallback branch.
        text = (aiter_root / name).read_text(encoding='utf-8', errors='replace')
        arch_text_hints = ','.join(a for a in ARCH if a in text.lower())
        last_pr, last_pr_sha = latest_pr.get(name, ('', ''))
        start_pr, start_pr_sha = origin_pr.get(name, ('', ''))
        origin_sha = introduction.get(name, ('', ''))[0]
        touch_sha = latest_touch.get(name, ('', ''))[0]
        rows.append(dict(category=category(name), backend=backend(name), arch=arch,
                         arch_evidence=arch_evidence, arch_text_hints=arch_text_hints,
                         kind=scope, path=name,
                         origin_pr=start_pr,
                         origin_pr_url=f'https://github.com/ROCm/aiter/pull/{start_pr}' if start_pr else '',
                         origin_commit=origin_sha,
                         latest_pr=last_pr,
                         latest_pr_url=f'https://github.com/ROCm/aiter/pull/{last_pr}' if last_pr else '',
                         latest_pr_commit=last_pr_sha,
                         last_touch_commit=touch_sha, pinned_head=commit))
    rows.sort(key=lambda r: (SECTION.index(r['category']), r['backend'], r['arch'], r['path']))
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / 'sources.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row['category'], row['arch'])].append(row)
    totals = Counter(r['category'] for r in rows)
    arch_counts = Counter(r['arch'] for r in rows)
    lines = [
        '# AITER kernel source inventory — pinned snapshot', '',
        f'Local upstream: `ROCm/aiter` commit `{commit}`. Generated from {len(raw)} tracked paths and local file Git history.',
        '',
        '> **Scope:** These are **source candidates / dispatch adapters / ASM registry CSVs**, not GPU entry-point symbols or proven runtime coverage. '
        'A source grouped as `unresolved` has no arch in its *path*; it is **not** an absence claim for gfx950/gfx1250. '
        'A path containing gfx950 only proves the source is labelled for that target, not that it compiled, launched or passed. '
        'Origin PR = earliest file-addition commit with a PR number in its subject (when history exists); latest PR = most recent touching commit bearing a PR number. '
        'Both link to the upstream pull request and are **provenance**, not an endorsement of all code in the file. '
        'The `arch_text_hints` CSV field contains literal gfx tokens from source, including possibly comments/negative guards, and is NOT support evidence. '
        'No inferred PR numbers. Former/renamed files outside HEAD and embedded binary `.co` objects are not individual rows. '
        'The [machine-readable source table](<sources.csv>) gives exact path, SHA, evidence level and unresolved entries.',
        '', '## Coverage', '',
        '| Class | Candidate files |', '|---|---:|',
    ]
    for category_name in SECTION:
        if totals[category_name]:
            lines.append(f'| {category_name} | {totals[category_name]} |')
    lines += ['', f'Total: **{len(rows)}** candidate paths; explicit gfx942/gfx950/gfx1250 path tags: '
              + ', '.join(f'{a}={arch_counts[a]}' for a in ARCH)
              + f'; unresolved path architecture={arch_counts["unresolved"]}.',
              '', '## Browse by operator and architecture', '',
              'For each family × arch group below, PRs are taken from the representative path’s actual local git history. '
              'Explore the complete table before selecting a source: one family contains many distinct subkernels and backends.', '']
    for cat in SECTION:
        if not totals[cat]: continue
        lines += [f'### {cat}', '', '| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |',
                  '|---|---:|---|---|---|']
        keys = sorted((k for k in grouped if k[0] == cat), key=lambda k: (k[1] == 'unresolved', k[1]))
        for key in keys:
            entries = grouped[key]
            # Prefer implementation-like file with meaningful PR; otherwise label is still honest.
            ranked = sorted(entries, key=lambda r: (
                r['kind'] not in ('implementation-candidate', 'python-kernel-or-dispatch'),
                r['kind'] == 'asm-config',
                any(t in r['path'].lower() for t in ('_tune.', '/utils', '/pybind/', '/cpp_itfs/')),
                not r['origin_pr'], not r['latest_pr'], len(r['path'])))
            row = ranked[0]
            source = f'{file_link(row["path"])} `{Path(row["path"]).name}` ({row["backend"]}, {row["kind"]})'
            lines.append(f'| `{key[1]}` | {len(entries)} | {source} | '
                         f'{pr_link(row["origin_pr"], row["origin_commit"])} | '
                         f'{pr_link(row["latest_pr"], row["latest_pr_commit"])} |')
        lines.append('')
    lines += ['## Per-source architecture and PR pages', '',
              'Every indexed candidate is listed in its operator page with the path-level architecture evidence, backend, origin/last-touch PR and commit. '
              'These pages are for discovery, not proof of runtime dispatch or readiness for Opus porting.', '']
    category_dir = dest / 'categories'
    category_dir.mkdir(parents=True, exist_ok=True)
    for cat in SECTION:
        bucket = [r for r in rows if r['category'] == cat]
        if not bucket: continue
        lines.append(f'- [{cat} ({len(bucket)} sources)](<categories/{cat}.md>)')
        sub = [f'# {cat} — source-level candidates by architecture', '',
               f'Pinned ROCm/aiter `{commit}`. [Back to overview](<../index.md>). '
               'Listed architecture is only an explicit path tag or unresolved. PR links come from the local file Git history.', '']
        for arch in (*ARCH, 'unresolved'):
            selected = [r for r in bucket if r['arch'] == arch]
            if not selected: continue
            sub += [f'## {arch} ({len(selected)})', '',
                    '| Backend | File / role | Origin PR | Latest touching PR |',
                    '|---|---|---|---|']
            for row in selected:
                # Category pages live one level deeper than index.md.
                link = f'[source](<../../../../aiter/{row["path"]}>)'
                role = row['kind']
                sub.append(f'| {row["backend"]} | {link} `{row["path"]}` ({role}) | '
                           f'{pr_link(row["origin_pr"], row["origin_commit"])} | '
                           f'{pr_link(row["latest_pr"], row["latest_pr_commit"])} |')
            sub.append('')
        (category_dir / f'{cat}.md').write_text('\n'.join(sub), encoding='utf-8')
    hint_rows = [r for r in rows if r['arch'] == 'unresolved' and r['arch_text_hints']]
    hint_page = ['# Architecture review queue — NOT runtime support', '',
                 f'Pinned `ROCm/aiter` commit `{commit}`. Of {arch_counts["unresolved"]} path-unresolved sources, '
                 f'{len(hint_rows)} contain at least one literal gfx token; the rest have no such token. '
                 'Token presence could be a negative guard, comment, fallback, or implementation; never promote it as support without reading public dispatch/build tests.', '']
    for a in ARCH:
        matched = [r for r in hint_rows if a in r['arch_text_hints'].split(',')]
        hint_page += [f'## {a} — {len(matched)} text hints needing dispatch review', '',
                      '| Candidate source (arch UNRESOLVED) | Backend | File PR |', '|---|---|---|']
        for row in matched:
            hint_page.append(f'| [source](<../../../aiter/{row["path"]}>) `{row["path"]}` | '
                             f'{row["backend"]} | {pr_link(row["latest_pr"], row["latest_pr_commit"])} |')
        hint_page.append('')
    (dest / 'arch-review.md').write_text('\n'.join(hint_page), encoding='utf-8')
    groups = defaultdict(list)
    for row in rows:
        groups[(row['category'], group_key(row['path']))].append(row)
    group_lines = ['# AITER source-family groups — directory-level reading map', '',
                   f'Pinned `ROCm/aiter` `{commit}`. **Groups are directories/stems, not one-for-one kernel symbols.** '
                   'Arch values are explicit path tags only; unresolved means inspect dispatch/build guards. '
                   '[All per-file entries](<index.md>).', '']
    for cat in SECTION:
        bucket_keys = sorted(key for key in groups if key[0] == cat)
        if not bucket_keys: continue
        group_lines += [f'## {cat} ({len(bucket_keys)} groups)', '',
                        '| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |',
                        '|---|---:|---|---|---|']
        for key in bucket_keys:
            bucket = groups[key]
            arch_set = {arch for row in bucket for arch in row['arch'].split(',')}
            arch = ', '.join(sorted(arch_set))
            representative = sorted(bucket, key=lambda r: (r['kind'] != 'implementation-candidate',
                                                           r['kind'] == 'asm-config',
                                                           not r['origin_pr'], len(r['path'])))[0]
            group_lines.append(f'| `{key[1]}` | {len(bucket)} | {arch} | '
                               f'{file_link(representative["path"])} `{Path(representative["path"]).name}` | '
                               f'{pr_link(representative["origin_pr"], representative["origin_commit"])} |')
        group_lines.append('')
    (dest / 'groups.md').write_text('\n'.join(group_lines), encoding='utf-8')
    lines += ['', '- [Directory/stem-level kernel source groups (not GPU symbols)](<groups.md>)',
              '- [Path-unresolved files containing gfx tokens — review queue, NOT support evidence](<arch-review.md>)',
              '', '## How to interpret this first pass', '',
              '- **Architecture refinement is mandatory.** Inspect public Python routing, build target guards, architecture-specific `csrc/` sources and ASM CSV before producing a kernel × arch porting card. Explicit path names are strong *inventory* hints, not device tests.',
              '- **Do not infer a missing kernel from no literal name.** A concept can hide under a wrapper or a different backend. Record the exact paths, aliases, search terms and Git range before claiming it absent.',
              '- **PRs are historical links, not performance evidence.** Some touching PRs are fixes or refactors. Check their diff, exact source revision, and tests before calling a feature “introduced” or “optimized” by that PR.',
              '- **Potential duplicates are separate**: Triton/Gluon, FlyDSL, CK, ASM, HIP and Opus implementations may expose one public API with different semantic support. Do not count every header/dispatcher as one distinct implemented GPU kernel.',
              '- **No Opus rewrite is implied here.** Before porting, build an exact feature matrix (dtype, shape, stride, layout, masking, semantics, arch/stepping, source PR and tests). Each Opus port is a new versioned candidate, not an automatically portable translation.',
              '']
    (dest / 'index.md').write_text('\n'.join(lines), encoding='utf-8')
    return rows


if __name__ == '__main__':
    if len(sys.argv) != 6:
        raise SystemExit('usage: python build_inventory.py AITER_ROOT OUTPUT_DIR PATHS_FILE HISTORY_FILE PINNED_SHA')
    files = generate(*(Path(sys.argv[i]) for i in range(1, 5)), sys.argv[5])
    print(f'indexed {len(files)} candidate sources')
