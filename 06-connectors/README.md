# TGF — Service Connectors

Ready-to-wire packs that connect the **TGF** brand to external design,
video, code, and content tools. Every pack is generated from `brand.json`
(the single source of truth) and the universal manifest `../brand-kit.json`.

| Connector | Folder | What it gives the service |
|-----------|--------|---------------------------|
| Universal brand kit | `../brand-kit.json` | Service-agnostic JSON: colors, type, logos, voice, motion |
| Claude Design | `claude-design/` | Master tokens + submission doc for Claude's design tool |
| Codex | `codex/` | `AGENTS.md` handoff + entry points for the coding agent |
| Replit | `replit/` | Token files + Replit Agent starter prompt + config |
| Figma | `figma/` | W3C / Tokens Studio token JSON for the Figma plugin |
| Canva | `canva/` | Canva Brand Kit shape: colors, font pairs, logo files |
| HeyGen | `heygen/` | Brand kit + logo/lower-third assets + avatar script pack |
| Higgsfield | `higgsfield/` | Cinematic style pack + ready prompt pack (with negatives) |
| CapCut | `capcut/` | Brand kit + intro/outro/lower-third assets + caption spec |
| Gamma | `gamma/` | Pointer to the deck/doc/social templates in `04-applications/gamma/` |

## How to use

1. Pick the connector for your tool.
2. Read its `README.md` — it lists exactly what to paste, upload, or import.
3. Never hand-edit downstream artifacts. To change the brand, edit `brand.json`
   then re-run `python3 tools/generate_service_connectors.py tgf`.

The selected logos in `02-identity/logo/` and `_canonical-logos/tgf/` are
canonical. Connectors reference and copy them — they never redraw them.
