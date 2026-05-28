# TGF — Claude Design Submission

This pack is what Claude (the assistant) consumes when generating on-brand work
for **TGF**. It pairs the shared master tokens with this brand's identity
layer.

## Inheritance

- **Master layer** (`master-tokens.css`): spacing, radius, breakpoints, motion
  easing, elevation, z-index — shared across the whole brand family.
- **Brand layer** (`../../03-system/tokens.css`): color palette, typography,
  iconography — specific to TGF.

A brand's `tokens.css` imports the master file and overrides only the identity
layer.

## At a glance

| Property | Value |
|----------|-------|
| Archetype | Ruler |
| Primary | `#123B87` |
| Secondary | `#29B7D3` |
| Display / Body / Mono | Sora / IBM Plex Sans / IBM Plex Mono |
| Voice | precise, high-agency, measured |

## Entry points for Claude

1. `../../brand.json` — source of truth.
2. `../../brand-kit.json` — universal manifest (fastest to parse).
3. `../../03-system/tokens.css` and `tokens.ts` — design tokens.
4. `../../02-identity/logo/` — selected logo suite (do not redraw).
5. `../../05-guidelines/brand-book.html` — visual summary.

## Rules

- Do not distort or redraw the mark outside documented variations.
- Do not introduce new colors outside the approved palette.
- Do not replace the display or body typefaces with near-matches.
- Do not use the optional tagline as a mandatory lockup in every application.
