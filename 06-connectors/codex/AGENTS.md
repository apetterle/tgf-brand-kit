# AGENTS.md — TGF brand repository

You are working inside the **TGF** brand kit. Treat `brand.json` as the
single source of truth and never invent colors, fonts, or logo treatments.

## Where things are

- `brand.json` — canonical brand definition.
- `brand-kit.json` — universal, machine-readable manifest (parse this first).
- `02-identity/logo/` — selected logos. `mark.svg` for avatars/favicons,
  `primary.svg` / `horizontal.svg` for full lockups. Do **not** redraw them.
- `02-identity/logo/high-res/` — full-resolution PNG exports.
- `03-system/tokens.css`, `tokens.ts`, `tailwind.config.cjs` — design tokens.
- `03-system/components/` — HTML component contracts.
- `04-applications/` — channel templates (web, social, gamma, video, print, email).
- `06-connectors/` — packs for other services.

## Brand guardrails

- Colors: primary `#123B87`, secondary `#29B7D3`, accents `#56C9E8`, `#0F2752`.
- Type: Sora (display), IBM Plex Sans (body), IBM Plex Mono (mono) — all Google Fonts.
- Voice: precise, high-agency, measured. Use framework, catalyze, govern, align; avoid synergy, game-changing, best-in-class, disruptive.
- Accessibility floor: WCAG 2.2 AA (see `02-identity/color/wcag-matrix.md`).

## Rebuild

After editing `brand.json`:

```bash
python3 tools/generate_service_connectors.py tgf
```
