# Fonts for scripts/docs/build_milestone_b.py

Static TrueType files downloaded from Google Fonts on 13 December 2026 (css API v1, Latin subset).
All three families are licensed under the SIL Open Font License 1.1 (https://openfontlicense.org).

- Literata 400, 400 italic, 600: reading text
- IBM Plex Sans 400, 500, 600: display and labels
- IBM Plex Mono 400, 500: code, identifiers, table and exhibit numbers

The `*-symbols.ttf` files are subsets of the same families and weights, requested from the Google
Fonts css API on 13 December 2026 with `text=` set to U+2192, U+2248 and U+2264 (→ ≈ ≤), which the
Latin files lack. The build scripts load them with `unicode-range`, so no glyph falls back to
another family.
