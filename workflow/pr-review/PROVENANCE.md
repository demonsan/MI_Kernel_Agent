# Provenance and sync policy

This directory is a **copy**, not the origin. Read this before editing anything in it.

## Where the canonical copy lives

    repository   ROCm/aiter
    branch       blyu/review_agent_loop
    path         .agent_loop/
    commit       654bf62075c8f6421aa90da64d1783443b103693
    copied       2026-09-10

The canonical copy sits next to the two skills it drives — `.claude/skills/review-pr` and
`.claude/skills/validate-kernel-pr` — because it consumes their CLI surface and has to move when
they do. That is also where it is reviewed.

## Why a copy exists here at all

This repository is internal-only, so it is the one place where the loop may carry **filled-in
configuration**: real hosts, real container names, real model routes. The aiter copy cannot, and
ships only `config/loop.example.json` with placeholders.

Put an actual configuration at `config/loop.internal.json`. It is covered by the `.gitignore` in
this directory (`config/loop.json` and key patterns); add `loop.internal.json` there too if you
intend to commit real hostnames and would rather not.

## Sync policy

**Fix bugs upstream first.** A divergence here that the aiter copy does not have becomes invisible
the moment anyone re-syncs, and the same bug then has to be found twice — which is exactly the
failure mode `loop.md` §8.5 describes for PR rounds.

To check whether this copy has drifted:

```bash
# from a checkout of ROCm/aiter at the branch above
diff -ru .agent_loop <this directory> --exclude PROVENANCE.md --exclude 'loop.internal.json'
```

Expected differences: this file, and any `config/loop.internal.json` you added. Anything else means
one of the two copies moved and the other did not.

## What must not be copied back upstream

If you edit this copy and want the change in aiter, carry the *change*, never the file:

- no real hostnames, usernames, uid:gid pairs or internal IP addresses,
- no model route names or gateway details,
- no absolute paths from anyone's machine,
- no private keys, tokens or key filenames.

The aiter copy was scanned clean of all of the above before it was pushed; a careless copy-back
would undo that silently.

## Verifying this copy works

```bash
node tools/dryrun.mjs      # stubs the harness hooks, calls no model, asserts every guard fires
```

10/10 is the only acceptable result. It was 10/10 from this directory at the time of the copy.
