# TGF — Claude / AI agent handoff

Use this repository as the source of truth for **TGF** brand and design work.

## Read first
1. `brand-kit.json` — universal manifest (fastest, fully machine-readable).
2. `brand.json` — canonical definition with strategy, governance, and voice.

## Entry points
- Logos: `02-identity/logo/` — `mark.svg` for avatars/favicons,
  `primary.svg` / `horizontal.svg` for full lockups. High-res PNGs in
  `02-identity/logo/high-res/`. **Never redraw the logos.**
- Tokens: `03-system/tokens.css`, `tokens.ts`, `tailwind.config.cjs`.
- Components: `03-system/components/`.
- Brand book: `05-guidelines/brand-book.html`.
- Service packs: `06-connectors/`.

## Guardrails
- Colors: primary `#123B87`, secondary `#29B7D3`. Stay inside the palette.
- Type: Sora (display), IBM Plex Sans (body), IBM Plex Mono (mono) — Google Fonts.
- Voice: precise, high-agency, measured. Use framework, catalyze, govern, align; avoid synergy, game-changing, best-in-class, disruptive.
- Accessibility: WCAG 2.2 AA floor (`02-identity/color/wcag-matrix.md`).

## Regeneration rule
After editing `brand.json`, run `python3 tools/generate_service_connectors.py tgf`
and verify the selected logos still match `_canonical-logos/tgf/`.
