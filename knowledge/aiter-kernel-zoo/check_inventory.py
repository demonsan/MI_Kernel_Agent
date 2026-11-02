#!/usr/bin/env python3
"""Static consistency audit of the pinned private AITER source inventory."""
from __future__ import annotations
import csv
import re
import sys
from collections import Counter
from pathlib import Path

ARCH_TAG = re.compile(r'gfx(?:942|950|1250)')
PR_URL = re.compile(r'^https://github\.com/ROCm/aiter/pull/(\d+)$')
REL_LINK = re.compile(r'\]\(<([^>]+)>\)')


def main():
    root = Path(__file__).resolve().parent
    aiter = root.parents[2] / 'aiter'
    if not aiter.is_dir():
        raise AssertionError(f'aiter checkout missing: {aiter}')
    with (root / 'sources.csv').open(encoding='utf-8', newline='') as f:
        entries = list(csv.DictReader(f))
    assert entries, 'empty inventory'
    tracked_source = root / '.tracked-paths.tmp'
    # An optional, uncommitted git ls-files export proves tracking at generation
    # time. Once cleaned up, keep validating file existence and link integrity.
    tracked_set = set(tracked_source.read_text(encoding='utf-8-sig').splitlines()) if tracked_source.exists() else None
    seen = set()
    for entry in entries:
        path = entry['path']
        assert path not in seen, f'duplicate: {path}'
        seen.add(path)
        assert (tracked_set is None or path in tracked_set) and (aiter / path).is_file(), f'not present in pinned checkout: {path}'
        assert entry['pinned_head'] == '475cf0f607d71010a02288094f20e97254d7d2d2'
        tokens = ARCH_TAG.findall(path)
        expected = ','.join(x for x in ('gfx942', 'gfx950', 'gfx1250') if x in tokens) if tokens else 'unresolved'
        assert entry['arch'] == expected, f'path-only architecture mismatch: {path}'
        for role in ('origin', 'latest'):
            pr, url = entry[f'{role}_pr'], entry[f'{role}_pr_url']
            if pr:
                match = PR_URL.fullmatch(url)
                assert match and match.group(1) == pr, f'bad {role} URL for {path}'
                assert len(entry[f'{role}_commit' if role == 'origin' else 'latest_pr_commit']) == 40
            else:
                assert not url, f'unverified PR URL for {path}'
    pages = [root / 'index.md', root / 'operators.md', root / 'groups.md', root / 'arch-review.md', *sorted((root / 'categories').glob('*.md'))]
    for page in pages:
        text = page.read_text(encoding='utf-8')
        for destination in REL_LINK.findall(text):
            if destination.startswith('https://'):
                assert PR_URL.fullmatch(destination), f'unexpected external link: {page}: {destination}'
                continue
            file_path, _, fragment = destination.partition('#')
            target = (page.parent / file_path).resolve()
            assert target.is_file(), f'broken local link: {page}: {destination}'
            if fragment and file_path.endswith('.md'):
                # Line fragments are checked for basic bounds, not anchors.
                if fragment.startswith('L'):
                    first = int(fragment[1:].split('-')[0])
                    assert first <= len(target.read_text(encoding='utf-8').splitlines()), f'out-of-range line link: {destination}'
    for row in __import__('build_operator_view').ROWS:
        assert row[3] in seen, f'curated source absent: {row[3]}'
    print(f'PASS: {len(entries)} unique candidate paths, {len(pages)} markdown pages, '
          f'{len(__import__("build_operator_view").ROWS)} curated kernel-arch rows, '
          f'{sum(bool(x["origin_pr_url"]) for x in entries)} origin PR URLs; '
          f'unresolved-arch={Counter(x["arch"] for x in entries)["unresolved"]}')


if __name__ == '__main__':
    try: main()
    except Exception as exc:
        print(f'FAIL: {exc}', file=sys.stderr)
        raise
