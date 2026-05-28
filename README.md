# TGF — Brand Kit

[![brand](https://img.shields.io/badge/brand-tgf-123B87.svg)](brand.json)

The complete, service-ready brand system for **TGF** —
strategic transformation framework.

> Catalyzing strategy with structure.

`brand.json` is the single source of truth. `brand-kit.json` is the universal,
machine-readable manifest any tool can ingest.

## Quick reference

| | |
|---|---|
| Archetype | Ruler |
| Primary color | `#123B87` |
| Secondary color | `#29B7D3` |
| Accents | `#56C9E8`, `#0F2752` |
| Display / Body / Mono | Sora / IBM Plex Sans / IBM Plex Mono |
| Voice | precise, high-agency, measured |

## Structure

```
tgf/
├── brand.json                 # single source of truth
├── brand-kit.json             # universal manifest (parse this first)
├── 01-strategy/               # positioning, audience, DNA, voice, ecosystem
├── 02-identity/               # logo suite (+ high-res/), color, type, icons, imagery
├── 03-system/                 # tokens.css / tokens.ts / tailwind + components
├── 04-applications/           # web, social, gamma, presentation, print, email, video
├── 05-guidelines/             # brand book (HTML + PDF), usage do/don't
├── 06-connectors/             # ready packs: Claude Design, Codex, Replit, Figma,
│                              #   Canva, HeyGen, Higgsfield, CapCut, Gamma
├── 99-deploy/                 # asset manifest, audits, changelog, handoff
└── tools/                     # generators (additive, non-destructive)
```

## Use it with a service

| Service | Start here |
|---------|-----------|
| Claude Design | `06-connectors/claude-design/` |
| Codex / coding agents | `AGENTS.md`, `06-connectors/codex/` |
| Replit | `06-connectors/replit/` |
| Figma (Tokens Studio) | `06-connectors/figma/figma-tokens.json` |
| Canva | `06-connectors/canva/` |
| HeyGen | `06-connectors/heygen/` |
| Higgsfield | `06-connectors/higgsfield/` |
| CapCut | `06-connectors/capcut/` |
| Gamma | `04-applications/gamma/` |
| Instagram / LinkedIn / X / YouTube | `04-applications/social/` |

## Logos

Selected logos are canonical and live in `02-identity/logo/` (SVG + PNG) with
full-resolution exports in `02-identity/logo/high-res/`. The chosen-direction
source is `_canonical-logos/tgf/`. **Do not redraw or substitute the logos.**

## Regenerate

After editing `brand.json`:

```bash
python3 tools/generate_service_connectors.py tgf
```

This is additive — it refreshes `brand-kit.json`, `high-res/`, and `06-connectors/`
without touching selected logos or hand-authored strategy.

---
*Part of the Project Factory brand family · governed by the Branding Machine
strategy → identity → system → applications → guidelines → deploy pipeline.*
