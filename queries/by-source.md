# Query Index — by Source

Generated from public pack data. Source-type pages provide reference metadata.

## Sources

- [demo-ref-card](wiki/demo-ref-card.md) — DEMO Reference Card (Synthetic) — source
  - Kind: vendor-doc (synthetic)
  - Version: 2024-01-DEMO
  - Locator: (synthetic — no real document)

## Note on sources/ directory

The `sources/` directory mentioned in the repository structure is not currently used.
All source-type pages live in the `wiki/` directory alongside other page types. Source
pages have `type: "source"` in their frontmatter and store locator/kind/version metadata
directly. This is the actual layout; there are no separate source files in `sources/`.