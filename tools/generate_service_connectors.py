#!/usr/bin/env python3
"""Additive service-connector + high-resolution generator.

For each brand under ``brands/<slug>/`` this script reads ``brand.json`` (the
single source of truth) plus the already-selected logo assets and ADDS, without
ever overwriting the chosen logos or hand-authored strategy docs:

  * 02-identity/logo/high-res/      full-resolution @8x logo set + favicon raster set
  * 02-identity/logo/original-png-backup/  parity backup of the master PNGs
  * brand-kit.json                  one universal, service-agnostic manifest
  * 06-connectors/                  ready-to-wire packs for external services:
        claude-design/  codex/  replit/  figma/  canva/
        heygen/  higgsfield/  capcut/  gamma/ (pointer)
  * Per-repo top files              README.md, CLAUDE.md, AGENTS.md, LICENSE,
                                    .gitignore  (so each brand folder is a
                                    self-contained, publishable repository)
  * 99-deploy/asset-manifest.json   rebuilt to reflect the full tree

The script is idempotent: running it again refreshes generated files and leaves
selected logos and strategy content alone.

Usage (from the repo root that contains ``brands/``):

    python3 tools/generate_service_connectors.py            # every brand
    python3 tools/generate_service_connectors.py ai-trust   # one brand
"""

from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

try:
    from PIL import Image
    HAVE_PIL = True
except Exception:  # pragma: no cover - Pillow is expected but optional
    HAVE_PIL = False

ROOT = Path(__file__).resolve().parents[1]
# Layout detection: monorepo (workspace with brands/<slug>/) vs. single-brand
# repo (brand.json sits at the repo root, next to this tools/ folder).
MONOREPO = (ROOT / "brands").is_dir()
BRANDS_DIR = (ROOT / "brands") if MONOREPO else ROOT
# In the monorepo the master tokens live under brands/claude-design; in a
# single-brand repo they are vendored into 06-connectors/claude-design.
MASTER_TOKENS = (
    BRANDS_DIR / "claude-design" / "tokens" / "master-tokens.css" if MONOREPO
    else ROOT / "06-connectors" / "claude-design" / "master-tokens.css"
)


def discover_brands() -> List[str]:
    if not MONOREPO:
        return [ROOT.name]
    return sorted(
        p.name for p in BRANDS_DIR.iterdir()
        if p.is_dir() and (p / "brand.json").exists()
    )


def brand_path(slug: str) -> Path:
    return (BRANDS_DIR / slug) if MONOREPO else ROOT

# Logo variants that are real, usable lockups (clearspace/construction are spec
# diagrams and are intentionally excluded from the consumable logo list).
USABLE_LOGOS = [
    "primary", "horizontal", "stacked", "mark",
    "mono-black", "mono-white", "inverse", "favicon", "social-avatar",
]
# Everything that should get a high-res @8x copy (includes the spec diagrams).
HIRES_VARIANTS = USABLE_LOGOS + ["clearspace", "construction"]

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def hex_to_rgb(value: str) -> List[int]:
    v = value.lstrip("#")
    return [int(v[i:i + 2], 16) for i in (0, 2, 4)]


def phrase(s: str) -> str:
    """Trim whitespace and a single trailing period for clean mid-sentence use."""
    return (s or "").strip().rstrip(".").strip()


def copy_png(src: Path, dst: Path) -> bool:
    if not src.exists():
        return False
    if src.resolve() == dst.resolve():
        return True
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def raster(src: Path, dst: Path, size: int) -> bool:
    """High-quality downscale of a square-ish master to ``size`` px (Pillow)."""
    if not (HAVE_PIL and src.exists()):
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = im.convert("RGBA")
        im.thumbnail((size, size), Image.LANCZOS)
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        canvas.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im)
        canvas.save(dst)
    return True


def google_fonts_family(family: str, weights: List[int]) -> str:
    fam = family.replace(" ", "+")
    wts = ";".join(str(w) for w in weights) if weights else "400"
    return f"{fam}:wght@{wts}"


def google_fonts_url(families: List[Tuple[str, List[int]]]) -> str:
    parts = "&".join(f"family={google_fonts_family(f, w)}" for f, w in families)
    return f"https://fonts.googleapis.com/css2?{parts}&display=swap"


def font_block(spec: dict) -> dict:
    fam = spec["family"]
    weights = spec.get("weights", [400])
    return {
        "family": fam,
        "source": spec.get("source", "Google Fonts"),
        "weights": weights,
        "googleFontsSpecimen": f"https://fonts.google.com/specimen/{fam.replace(' ', '+')}",
        "cssImportUrl": google_fonts_url([(fam, weights)]),
        "cssStack": f'"{fam}", system-ui, sans-serif',
    }


# --------------------------------------------------------------------------- #
# universal brand-kit.json (the keystone manifest every service can ingest)
# --------------------------------------------------------------------------- #
def build_brand_kit(slug: str, d: dict) -> dict:
    meta = d["meta"]
    color = d["identity"]["color"]
    typo = d["identity"]["typography"]
    voice = d["voice"]
    name = meta["name"]

    def color_obj(c: dict) -> dict:
        return {
            "name": c["name"],
            "hex": c["hex"].upper(),
            "rgb": hex_to_rgb(c["hex"]),
            "usage": c.get("usage", ""),
            "onLight": c.get("onLight"),
            "onDark": c.get("onDark"),
        }

    logos = {}
    for v in USABLE_LOGOS:
        logos[v] = {
            "svg": f"02-identity/logo/{v}.svg",
            "png": f"02-identity/logo/{v}.png",
            "highRes": f"02-identity/logo/high-res/{v}@8x.png",
        }

    families = [
        (typo["display"]["family"], typo["display"].get("weights", [400, 700])),
        (typo["body"]["family"], typo["body"].get("weights", [400, 700])),
        (typo["mono"]["family"], typo["mono"].get("weights", [400])),
    ]

    return {
        "$schema": "https://schemas.projectfactory.brand/brand-kit/v1.json",
        "spec": "universal-brand-kit/1.0",
        "generatedAt": NOW,
        "brand": {
            "name": name,
            "slug": slug,
            "owner": meta.get("owner", ""),
            "version": meta.get("version", "1.0.0"),
            "tagline": voice["samples"].get("headline", ""),
            "category": d["strategy"]["positioning"].get("category", ""),
            "positioning": d["strategy"]["positioning"].get("ourBrand", ""),
            "audience": d["strategy"]["audience"].get("primary", ""),
            "archetype": d["strategy"]["dna"].get("archetype", ""),
            "channels": d["strategy"].get("channels", []),
        },
        "colors": {
            "primary": color_obj(color["primary"]),
            "secondary": color_obj(color["secondary"]),
            "accents": [color_obj(c) for c in color.get("accent", [])],
            "neutrals": [color_obj(c) for c in color.get("neutrals", [])],
            "semantic": {k: color_obj(v) for k, v in color.get("semantic", {}).items()},
            "darkMode": color.get("darkMode", {}),
        },
        "typography": {
            "display": font_block(typo["display"]),
            "body": font_block(typo["body"]),
            "mono": font_block(typo["mono"]),
            "combinedGoogleFontsUrl": google_fonts_url(families),
            "scale": typo.get("scale", {}),
            "lineHeights": typo.get("lineHeights", {}),
            "letterSpacing": typo.get("letterSpacing", {}),
        },
        "logos": {
            "files": logos,
            "canonicalSource": f"_canonical-logos/{slug}/",
            "usage": {
                "default": "horizontal",
                "fullLockup": "primary",
                "avatar": "mark",
                "favicon": "favicon",
                "onDarkBackground": "mono-white",
                "onLightBackground": "mono-black",
                "photographicBackground": "inverse",
                "social": "social-avatar",
            },
            "clearspace": d["identity"]["logo"].get("clearspaceUnit", ""),
            "minSizePx": d["identity"]["logo"].get("minSizePx", 24),
        },
        "iconography": d["identity"].get("iconography", {}),
        "imagery": d["identity"].get("imagery", {}),
        "motion": d["identity"].get("motion", {}),
        "system": d.get("system", {}),
        "voice": {
            "tone": voice.get("tone", []),
            "traits": d["strategy"]["dna"].get("brandVoiceTraits", []),
            "do": voice.get("rules", {}).get("do", []),
            "dont": voice.get("rules", {}).get("dont", []),
            "useWords": voice.get("vocabulary", {}).get("use", []),
            "avoidWords": voice.get("vocabulary", {}).get("avoid", []),
            "samples": voice.get("samples", {}),
        },
        "governance": d.get("governance", {}),
        "entryPoints": {
            "sourceOfTruth": "brand.json",
            "tokensCss": "03-system/tokens.css",
            "tokensTs": "03-system/tokens.ts",
            "tailwind": "03-system/tailwind.config.cjs",
            "brandBook": "05-guidelines/brand-book.html",
            "connectors": "06-connectors/",
        },
    }


# --------------------------------------------------------------------------- #
# high-resolution + favicon parity
# --------------------------------------------------------------------------- #
def build_high_res(brand_dir: Path) -> List[str]:
    created: List[str] = []
    logo_dir = brand_dir / "02-identity" / "logo"
    hi = logo_dir / "high-res"
    backup = logo_dir / "original-png-backup"

    for v in HIRES_VARIANTS:
        src = logo_dir / f"{v}.png"
        if copy_png(src, hi / f"{v}@8x.png"):
            created.append(str((hi / f"{v}@8x.png").relative_to(brand_dir)))
        if copy_png(src, backup / f"{v}.png"):
            created.append(str((backup / f"{v}.png").relative_to(brand_dir)))

    # favicon + app-icon raster set (service-ready square PNGs)
    fav_master = logo_dir / "favicon.png"
    avatar_master = logo_dir / "social-avatar.png"
    fav_dir = hi / "favicons"
    for size in (16, 32, 48, 64, 180, 192, 256, 512):
        if raster(fav_master, fav_dir / f"favicon-{size}.png", size):
            created.append(str((fav_dir / f"favicon-{size}.png").relative_to(brand_dir)))
    for size in (400, 512, 1024):
        if raster(avatar_master, fav_dir / f"avatar-{size}.png", size):
            created.append(str((fav_dir / f"avatar-{size}.png").relative_to(brand_dir)))
    return created


# --------------------------------------------------------------------------- #
# connector packs
# --------------------------------------------------------------------------- #
def primary_hex(d: dict) -> str:
    return d["identity"]["color"]["primary"]["hex"].upper()


def secondary_hex(d: dict) -> str:
    return d["identity"]["color"]["secondary"]["hex"].upper()


def accent_hexes(d: dict) -> List[str]:
    return [a["hex"].upper() for a in d["identity"]["color"].get("accent", [])]


def all_palette_hexes(d: dict) -> List[str]:
    color = d["identity"]["color"]
    out = [color["primary"]["hex"], color["secondary"]["hex"]]
    out += [a["hex"] for a in color.get("accent", [])]
    out += [n["hex"] for n in color.get("neutrals", [])]
    return [h.upper() for h in out]


def font_names(d: dict) -> Tuple[str, str, str]:
    t = d["identity"]["typography"]
    return t["display"]["family"], t["body"]["family"], t["mono"]["family"]


def gf_url_all(d: dict) -> str:
    t = d["identity"]["typography"]
    return google_fonts_url([
        (t["display"]["family"], t["display"].get("weights", [400, 700])),
        (t["body"]["family"], t["body"].get("weights", [400, 700])),
        (t["mono"]["family"], t["mono"].get("weights", [400])),
    ])


def connectors_readme(name: str, slug: str) -> str:
    return f"""# {name} — Service Connectors

Ready-to-wire packs that connect the **{name}** brand to external design,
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
   then re-run `python3 tools/generate_service_connectors.py {slug}`.

The selected logos in `02-identity/logo/` and `_canonical-logos/{slug}/` are
canonical. Connectors reference and copy them — they never redraw them.
"""


def claude_design_pack(brand_dir: Path, name: str, slug: str, d: dict) -> List[str]:
    out_dir = brand_dir / "06-connectors" / "claude-design"
    created = []
    if MASTER_TOKENS.exists():
        copy_png(MASTER_TOKENS, out_dir / "master-tokens.css")
        created.append("06-connectors/claude-design/master-tokens.css")
    disp, body, mono = font_names(d)
    doc = f"""# {name} — Claude Design Submission

This pack is what Claude (the assistant) consumes when generating on-brand work
for **{name}**. It pairs the shared master tokens with this brand's identity
layer.

## Inheritance

- **Master layer** (`master-tokens.css`): spacing, radius, breakpoints, motion
  easing, elevation, z-index — shared across the whole brand family.
- **Brand layer** (`../../03-system/tokens.css`): color palette, typography,
  iconography — specific to {name}.

A brand's `tokens.css` imports the master file and overrides only the identity
layer.

## At a glance

| Property | Value |
|----------|-------|
| Archetype | {d['strategy']['dna'].get('archetype','')} |
| Primary | `{primary_hex(d)}` |
| Secondary | `{secondary_hex(d)}` |
| Display / Body / Mono | {disp} / {body} / {mono} |
| Voice | {', '.join(d['voice'].get('tone', []))} |

## Entry points for Claude

1. `../../brand.json` — source of truth.
2. `../../brand-kit.json` — universal manifest (fastest to parse).
3. `../../03-system/tokens.css` and `tokens.ts` — design tokens.
4. `../../02-identity/logo/` — selected logo suite (do not redraw).
5. `../../05-guidelines/brand-book.html` — visual summary.

## Rules

{chr(10).join('- ' + m for m in d.get('governance', {}).get('misuses', []))}
"""
    write_text(out_dir / "README.md", doc)
    created.append("06-connectors/claude-design/README.md")
    return created


def codex_pack(brand_dir: Path, name: str, slug: str, d: dict) -> List[str]:
    out_dir = brand_dir / "06-connectors" / "codex"
    disp, body, mono = font_names(d)
    agents = f"""# AGENTS.md — {name} brand repository

You are working inside the **{name}** brand kit. Treat `brand.json` as the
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

- Colors: primary `{primary_hex(d)}`, secondary `{secondary_hex(d)}`, accents {', '.join('`'+h+'`' for h in accent_hexes(d)) or '—'}.
- Type: {disp} (display), {body} (body), {mono} (mono) — all Google Fonts.
- Voice: {', '.join(d['voice'].get('tone', []))}. Use {', '.join(d['voice'].get('vocabulary', {}).get('use', [])[:4])}; avoid {', '.join(d['voice'].get('vocabulary', {}).get('avoid', [])[:4])}.
- Accessibility floor: WCAG 2.2 AA (see `02-identity/color/wcag-matrix.md`).

## Rebuild

After editing `brand.json`:

```bash
python3 tools/generate_service_connectors.py {slug}
```
"""
    write_text(out_dir / "AGENTS.md", agents)
    write_text(out_dir / "README.md", f"""# Codex Connector — {name}

Drop this brand kit into an OpenAI Codex / coding-agent workflow. The agent
contract lives in `AGENTS.md` (and is mirrored at the repo root). It points the
agent at `brand.json`, the tokens, and the selected logos so generated UI,
sites, and assets stay on-brand.
""")
    return ["06-connectors/codex/AGENTS.md", "06-connectors/codex/README.md"]


def replit_pack(brand_dir: Path, name: str, slug: str, d: dict) -> List[str]:
    out_dir = brand_dir / "06-connectors" / "replit"
    created = []
    # copy token files so a Replit project can import them directly
    for fn in ("tokens.css", "tokens.ts", "tailwind.config.cjs"):
        src = brand_dir / "03-system" / fn
        if copy_png(src, out_dir / "tokens" / fn):
            created.append(f"06-connectors/replit/tokens/{fn}")
    disp, body, mono = font_names(d)
    prompt = f"""# Replit Agent Starter Prompt — {name}

Paste this into the Replit Agent when starting a {name} project.

---

Build the app using the **{name}** brand system. Use these exact tokens:

- **Primary** `{primary_hex(d)}` · **Secondary** `{secondary_hex(d)}` · **Accents** {', '.join(accent_hexes(d)) or '—'}
- **Dark mode** bg `{d['identity']['color'].get('darkMode', {}).get('bg', '')}` / surface `{d['identity']['color'].get('darkMode', {}).get('surface', '')}` / fg `{d['identity']['color'].get('darkMode', {}).get('fg', '')}`
- **Fonts** (Google Fonts): {disp} for headings, {body} for body, {mono} for code/labels.
  Load: `{gf_url_all(d)}`
- Import the full token set from `tokens/tokens.css` (CSS variables) or
  `tokens/tokens.ts` (TS object). Tailwind users: `tokens/tailwind.config.cjs`.
- Buttons are {d['system'].get('components', {}).get('button', {}).get('radius', 'pill')}-radius, {d['system'].get('components', {}).get('button', {}).get('height', '48px')} tall.
- Voice: {', '.join(d['voice'].get('tone', []))}. {d['voice'].get('samples', {}).get('longForm', '')}

Logos live in `assets/` (copied from the brand kit). Use `mark.png` for the
favicon and compact placements, `horizontal.png` in the navbar. Never redraw the logo.

---
"""
    write_text(out_dir / "replit-agent-prompt.md", prompt)
    created.append("06-connectors/replit/replit-agent-prompt.md")

    # config stubs
    write_text(out_dir / ".replit", f"""# Replit config stub for {name}
run = "echo 'See replit-agent-prompt.md and tokens/ to scaffold the {name} app.'"
[nix]
channel = "stable-24_05"
""")
    write_text(out_dir / "replit.nix", """{ pkgs }: {
  deps = [
    pkgs.nodejs_20
    pkgs.python311
  ];
}
""")
    created += ["06-connectors/replit/.replit", "06-connectors/replit/replit.nix"]

    # logos for the project
    for v in ("horizontal", "mark", "primary", "mono-white"):
        if copy_png(brand_dir / "02-identity" / "logo" / f"{v}.png", out_dir / "assets" / f"{v}.png"):
            created.append(f"06-connectors/replit/assets/{v}.png")

    write_text(out_dir / "README.md", f"""# Replit Connector — {name}

Everything a Replit project (or the Replit Agent) needs to build on-brand:

- `replit-agent-prompt.md` — paste-ready prompt with exact tokens.
- `tokens/` — `tokens.css`, `tokens.ts`, `tailwind.config.cjs` copied from the system.
- `assets/` — logo PNGs (navbar, favicon, hero).
- `.replit` / `replit.nix` — environment stubs.
""")
    created.append("06-connectors/replit/README.md")
    return created


def figma_pack(brand_dir: Path, name: str, slug: str, d: dict) -> List[str]:
    """W3C Design Tokens / Tokens Studio compatible JSON for the Figma plugin."""
    out_dir = brand_dir / "06-connectors" / "figma"
    color = d["identity"]["color"]
    typo = d["identity"]["typography"]

    def tok(value, ttype):
        return {"$value": value, "$type": ttype}

    colors = {
        "primary": tok(color["primary"]["hex"].upper(), "color"),
        "secondary": tok(color["secondary"]["hex"].upper(), "color"),
    }
    for i, a in enumerate(color.get("accent", []), start=1):
        colors[f"accent-{i}"] = tok(a["hex"].upper(), "color")
    neutrals = {f"neutral-{i}": tok(n["hex"].upper(), "color")
                for i, n in enumerate(color.get("neutrals", []))}
    semantic = {k: tok(v["hex"].upper(), "color") for k, v in color.get("semantic", {}).items()}

    scale = typo.get("scale", {}).get("steps", {})
    font_sizes = {k: tok(f"{v}rem", "dimension") for k, v in scale.items()}

    spacing = {str(s): tok(f"{s * d['system']['spacing']['baseUnit']}px", "dimension")
               for s in d["system"]["spacing"]["scale"]}
    radius = {k: tok(v, "borderRadius") for k, v in d["system"].get("radius", {}).items()}

    tokens = {
        "$description": f"{name} design tokens — W3C / Tokens Studio format for the Figma Tokens plugin.",
        "color": {"brand": colors, "neutral": neutrals, "semantic": semantic},
        "fontFamily": {
            "display": tok(typo["display"]["family"], "fontFamily"),
            "body": tok(typo["body"]["family"], "fontFamily"),
            "mono": tok(typo["mono"]["family"], "fontFamily"),
        },
        "fontSize": font_sizes,
        "spacing": spacing,
        "borderRadius": radius,
    }
    write_json(out_dir / "figma-tokens.json", tokens)
    write_text(out_dir / "README.md", f"""# Figma Connector — {name}

`figma-tokens.json` is in the **W3C Design Tokens** shape used by the
[Tokens Studio for Figma](https://tokens.studio) plugin.

## Import

1. In Figma, open **Tokens Studio** → **Settings** → **Tools** → **Import**.
2. Load `figma-tokens.json`.
3. Apply the token set — colors, type scale, spacing, and radii become Figma
   variables/styles named under `color.brand.*`, `fontSize.*`, `spacing.*`, etc.

Logos: import the SVGs from `../../02-identity/logo/` directly into your Figma
file (drag-and-drop). They are vector and scale cleanly.
""")
    return ["06-connectors/figma/figma-tokens.json", "06-connectors/figma/README.md"]


def canva_pack(brand_dir: Path, name: str, slug: str, d: dict) -> List[str]:
    out_dir = brand_dir / "06-connectors" / "canva"
    color = d["identity"]["color"]
    disp, body, mono = font_names(d)
    kit = {
        "spec": "canva-brand-kit/1.0",
        "brand": name,
        "colors": {
            "palette": all_palette_hexes(d),
            "primary": primary_hex(d),
            "secondary": secondary_hex(d),
            "accents": accent_hexes(d),
            "text": color.get("neutrals", [{}])[-1].get("hex", "#112338").upper(),
            "background": color.get("neutrals", [{}])[0].get("hex", "#FFFFFF").upper(),
        },
        "fonts": {
            "heading": disp,
            "body": body,
            "note": "All on Google Fonts; available in Canva's font picker.",
        },
        "logos": [f"logos/{v}.png" for v in ("primary", "horizontal", "mark", "mono-white")],
    }
    write_json(out_dir / "canva-brand-kit.json", kit)
    created = ["06-connectors/canva/canva-brand-kit.json"]
    for v in ("primary", "horizontal", "mark", "mono-white", "mono-black", "social-avatar"):
        if copy_png(brand_dir / "02-identity" / "logo" / f"{v}.png", out_dir / "logos" / f"{v}.png"):
            created.append(f"06-connectors/canva/logos/{v}.png")
    write_text(out_dir / "README.md", f"""# Canva Connector — {name}

Set up a Canva **Brand Kit** with these values (Canva Pro → Brand → Brand Kit).

## Brand colors
{chr(10).join('- `' + h + '`' for h in all_palette_hexes(d))}

## Fonts
- Heading: **{disp}**
- Body: **{body}**
(Both are Google Fonts and appear in Canva's font list.)

## Logos
Upload the PNGs in `logos/` (transparent). Use `mark.png` for the brand icon
slot and `horizontal.png` as the default logo.

`canva-brand-kit.json` captures the same values for any automation/API flow.
""")
    return created


def heygen_pack(brand_dir: Path, name: str, slug: str, d: dict) -> List[str]:
    out_dir = brand_dir / "06-connectors" / "heygen"
    disp, body, mono = font_names(d)
    voice = d["voice"]
    kit = {
        "spec": "heygen-brand-kit/1.0",
        "brand": name,
        "colors": {
            "primary": primary_hex(d),
            "secondary": secondary_hex(d),
            "accent": (accent_hexes(d) or [secondary_hex(d)])[0],
            "captionBg": d["identity"]["color"].get("darkMode", {}).get("bg", "#0C1C36"),
            "captionText": "#FFFFFF",
        },
        "fonts": {"heading": disp, "body": body},
        "logo": {"primary": "assets/horizontal.png", "mark": "assets/mark.png",
                 "onDark": "assets/mono-white.png"},
        "lowerThird": "assets/lower-third.png",
        "intro": "assets/title-card.png",
        "outro": "assets/end-card.png",
        "captionStyle": {"font": body, "maxLines": 2, "maxCharsPerLine": 32,
                         "heightPct": 4, "panel": "rounded-dark"},
    }
    write_json(out_dir / "heygen-brand-kit.json", kit)
    created = ["06-connectors/heygen/heygen-brand-kit.json"]

    asset_map = {
        "horizontal": "02-identity/logo/horizontal.png",
        "mark": "02-identity/logo/mark.png",
        "mono-white": "02-identity/logo/mono-white.png",
        "lower-third": "04-applications/video/lower-third.png",
        "title-card": "04-applications/video/title-card.png",
        "end-card": "04-applications/video/end-card-youtube.png",
    }
    for dst, src in asset_map.items():
        if copy_png(brand_dir / src, out_dir / "assets" / f"{dst}.png"):
            created.append(f"06-connectors/heygen/assets/{dst}.png")

    use = ", ".join(voice.get("vocabulary", {}).get("use", [])[:6])
    avoid = ", ".join(voice.get("vocabulary", {}).get("avoid", [])[:6])
    write_text(out_dir / "script-pack.md", f"""# {name} — HeyGen Avatar Script Pack

Voice: **{', '.join(voice.get('tone', []))}**. Use words: {use}. Avoid: {avoid}.

## Caption / lower-third style
- Font: {body}, ≤2 lines, ≤32 chars per line, ~4% of frame height, rounded dark panel.

## 30-second explainer (template)
**Hook (0–4s):** {voice['samples'].get('headline','')}
**Context (4–12s):** {voice['samples'].get('longForm','')}
**Value (12–24s):** State one concrete outcome for {d['strategy']['audience'].get('primary','the audience')}. Keep claims qualified.
**CTA (24–30s):** "{voice['samples'].get('microcopy','Learn more')}." End on the `end-card.png`.

## Talking-point bank
{chr(10).join('- ' + j for j in d['strategy']['audience'].get('jobsToBeDone', []))}

> Do not invent statistics. Keep the tone {', '.join(voice.get('tone', []))}.
""")
    created.append("06-connectors/heygen/script-pack.md")

    write_text(out_dir / "README.md", f"""# HeyGen Connector — {name}

Build a HeyGen **Brand Kit** and on-brand avatar videos.

## Setup
1. HeyGen → **Brand Kit** → upload logos from `assets/` (`horizontal.png`,
   `mark.png`, `mono-white.png` for dark scenes).
2. Set brand colors from `heygen-brand-kit.json` (primary `{primary_hex(d)}`).
3. Use `assets/title-card.png` as the intro and `assets/end-card.png` as the outro.
4. Add `assets/lower-third.png` as a name/title overlay.

## Scripts & captions
`script-pack.md` has a ready 30-second template, a talking-point bank, and the
caption style ({body}, ≤2 lines, ≤32 chars). Keep the {name} voice:
{', '.join(voice.get('tone', []))}.
""")
    return created


def higgsfield_pack(brand_dir: Path, name: str, slug: str, d: dict) -> List[str]:
    out_dir = brand_dir / "06-connectors" / "higgsfield"
    imagery = d["identity"].get("imagery", {})
    motion = d["identity"].get("motion", {})
    palette = all_palette_hexes(d)
    style = {
        "spec": "higgsfield-style-pack/1.0",
        "brand": name,
        "palette": palette,
        "primary": primary_hex(d),
        "mood": d["strategy"]["dna"].get("personalityAdjectives", []),
        "imageryStyle": imagery.get("style", ""),
        "treatments": imagery.get("treatments", []),
        "avoid": imagery.get("doNots", []),
        "motionPrinciples": motion.get("principles", []),
        "aspectRatios": ["16:9", "9:16", "1:1"],
    }
    write_json(out_dir / "style-pack.json", style)

    neg = ", ".join(phrase(x) for x in imagery.get("doNots", []))
    treat = ", ".join(phrase(x) for x in imagery.get("treatments", []))
    mood = ", ".join(d["strategy"]["dna"].get("personalityAdjectives", []))
    pal = ", ".join(palette[:6])
    style_str = phrase(imagery.get("style", "clean editorial"))
    audience = phrase(d["strategy"]["audience"].get("primary", ""))
    first_motion = phrase(motion.get("principles", ["slow reveal"])[0]) if motion.get("principles") else "slow reveal"
    write_text(out_dir / "prompt-pack.md", f"""# {name} — Higgsfield Cinematic Prompt Pack

Brand palette: {pal}. Mood: {mood}.
Imagery style: {style_str}.

## Reusable prompt scaffold
```
{{subject}}, {style_str}, {treat},
color palette {pal}, {mood} mood, soft volumetric light, premium corporate
film grade, shallow depth of field, 4k, cinematic --ar {{16:9|9:16|1:1}}
```

## Negative prompt (always include)
```
{neg}, lowres, cluttered, garish colors, stock-photo cheesiness, watermark, text artifacts
```

## Ready shots
- **Hero loop (16:9):** abstract {treat or 'brand motif'} in {primary_hex(d)} on a {d['identity']['color'].get('darkMode', {}).get('bg','deep navy')} ground; motion follows "{first_motion}".
- **Story (9:16):** single subject from the audience world ({audience}), calm motion, brand-tinted grade.
- **Square (1:1):** logo-adjacent motif, {mood} tone, looping.

Motion principles: {'; '.join(phrase(p) for p in motion.get('principles', []))}.
""")
    write_text(out_dir / "README.md", f"""# Higgsfield Connector — {name}

Generate on-brand cinematic image/video.

- `style-pack.json` — palette, mood, imagery treatments, and **what to avoid**
  (used as negative prompts).
- `prompt-pack.md` — a reusable prompt scaffold, a standing negative prompt, and
  three ready shots (16:9 / 9:16 / 1:1).

Keep generations inside the palette ({', '.join(palette[:4])}…) and never include
the avoid-list motifs.
""")
    return ["06-connectors/higgsfield/style-pack.json",
            "06-connectors/higgsfield/prompt-pack.md",
            "06-connectors/higgsfield/README.md"]


def capcut_pack(brand_dir: Path, name: str, slug: str, d: dict) -> List[str]:
    out_dir = brand_dir / "06-connectors" / "capcut"
    disp, body, mono = font_names(d)
    kit = {
        "spec": "capcut-brand-kit/1.0",
        "brand": name,
        "colors": {"primary": primary_hex(d), "secondary": secondary_hex(d),
                   "accents": accent_hexes(d)},
        "fonts": {"title": disp, "body": body},
        "assets": {"intro": "assets/title-card.png", "outro": "assets/end-card.png",
                   "lowerThird": "assets/lower-third.png", "logo": "assets/mark.png"},
        "captionStyle": {"font": body, "maxLines": 2, "maxCharsPerLine": 32, "heightPct": 4},
    }
    write_json(out_dir / "capcut-brand-kit.json", kit)
    created = ["06-connectors/capcut/capcut-brand-kit.json"]
    asset_map = {
        "title-card": "04-applications/video/title-card.png",
        "end-card": "04-applications/video/end-card-youtube.png",
        "lower-third": "04-applications/video/lower-third.png",
        "mark": "02-identity/logo/mark.png",
        "mono-white": "02-identity/logo/mono-white.png",
    }
    for dst, src in asset_map.items():
        if copy_png(brand_dir / src, out_dir / "assets" / f"{dst}.png"):
            created.append(f"06-connectors/capcut/assets/{dst}.png")
    write_text(out_dir / "README.md", f"""# CapCut Connector — {name}

Brand a CapCut edit fast.

- Colors: primary `{primary_hex(d)}`, secondary `{secondary_hex(d)}`.
- Title font **{disp}**, caption/body **{body}** (Google Fonts).
- `assets/` holds the intro (`title-card.png`), outro (`end-card.png`),
  `lower-third.png`, and logo PNGs.
- Captions: {body}, ≤2 lines, ≤32 chars/line, ~4% frame height.

`capcut-brand-kit.json` captures the same values for templated workflows.
""")
    return created


def gamma_pointer(brand_dir: Path, name: str) -> List[str]:
    out_dir = brand_dir / "06-connectors" / "gamma"
    write_text(out_dir / "README.md", f"""# Gamma Connector — {name}

Gamma templates already live in `../../04-applications/gamma/` (presentation,
document, webpage, social-square, social-carousel, social-story) with EN/PT
cover assets per logo variant.

- Machine-readable: `gamma-template.json` per format.
- Human guide: `gamma-template.md` per format.
- Live sync: run `tools/gamma_sync.py` from the workspace root (see
  `tools/GAMMA_SYNC.md`).

This pointer exists so every service has a consistent home under `06-connectors/`.
""")
    return ["06-connectors/gamma/README.md"]


# --------------------------------------------------------------------------- #
# repo-level files (make each brand folder a self-contained repository)
# --------------------------------------------------------------------------- #
def repo_readme(name: str, slug: str, d: dict) -> str:
    disp, body, mono = font_names(d)
    return f"""# {name} — Brand Kit

[![brand](https://img.shields.io/badge/brand-{slug}-{primary_hex(d).lstrip('#')}.svg)](brand.json)

The complete, service-ready brand system for **{name}** —
{d['strategy']['positioning'].get('category','')}.

> {d['voice']['samples'].get('headline','')}

`brand.json` is the single source of truth. `brand-kit.json` is the universal,
machine-readable manifest any tool can ingest.

## Quick reference

| | |
|---|---|
| Archetype | {d['strategy']['dna'].get('archetype','')} |
| Primary color | `{primary_hex(d)}` |
| Secondary color | `{secondary_hex(d)}` |
| Accents | {', '.join('`'+h+'`' for h in accent_hexes(d)) or '—'} |
| Display / Body / Mono | {disp} / {body} / {mono} |
| Voice | {', '.join(d['voice'].get('tone', []))} |

## Structure

```
{slug}/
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
source is `_canonical-logos/{slug}/`. **Do not redraw or substitute the logos.**

## Regenerate

After editing `brand.json`:

```bash
python3 tools/generate_service_connectors.py {slug}
```

This is additive — it refreshes `brand-kit.json`, `high-res/`, and `06-connectors/`
without touching selected logos or hand-authored strategy.

---
*Part of the Project Factory brand family · governed by the Branding Machine
strategy → identity → system → applications → guidelines → deploy pipeline.*
"""


def repo_claude_md(name: str, slug: str, d: dict) -> str:
    disp, body, mono = font_names(d)
    return f"""# {name} — Claude / AI agent handoff

Use this repository as the source of truth for **{name}** brand and design work.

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
- Colors: primary `{primary_hex(d)}`, secondary `{secondary_hex(d)}`. Stay inside the palette.
- Type: {disp} (display), {body} (body), {mono} (mono) — Google Fonts.
- Voice: {', '.join(d['voice'].get('tone', []))}. Use {', '.join(d['voice'].get('vocabulary', {}).get('use', [])[:4])}; avoid {', '.join(d['voice'].get('vocabulary', {}).get('avoid', [])[:4])}.
- Accessibility: WCAG 2.2 AA floor (`02-identity/color/wcag-matrix.md`).

## Regeneration rule
After editing `brand.json`, run `python3 tools/generate_service_connectors.py {slug}`
and verify the selected logos still match `_canonical-logos/{slug}/`.
"""


def repo_license(name: str) -> str:
    year = datetime.now().year
    return f"""Copyright (c) {year} Project Factory — {name}

BRAND ASSET LICENSE

The brand name, logos, wordmarks, and visual identity in this repository are
proprietary trademarks and assets of Project Factory / {name}. They are
published here to enable authorized design, content, and engineering workflows.

You MAY:
- Use these assets and tokens to produce {name}-branded materials on behalf of,
  or with the authorization of, the brand owner.
- Reference the structure, tokens, and code scaffolding for those purposes.

You MAY NOT:
- Use the {name} logos, name, or identity to represent any other product,
  organization, or person.
- Redraw, distort, or recolor the logos outside the documented variations.
- Imply endorsement or affiliation without written permission.

The accompanying tooling (Python generators, HTML/CSS scaffolding) is provided
"AS IS" without warranty of any kind.
"""


def repo_gitignore() -> str:
    return """# OS
.DS_Store
Thumbs.db

# Python
__pycache__/
*.pyc

# Confidential client material — never publish to a public repo
*Proposta*
*proposta*
*Medialivre*
*Malwee*
case-studies/
04-applications/presentation/case-studies/
04-applications/presentation/*Proposta*.pptx
04-applications/presentation/*Proposta*.pdf
# Client-final delivered decks (large, client-specific — not brand templates)
*-final-pt.pptx
*-final-en.pptx
BoardAcumen-final-pt.pptx

# Working scratch files
**/ChatGPT Image*.png
"""


def rebuild_manifest(brand_dir: Path) -> None:
    """Rebuild 99-deploy/asset-manifest.json from the current tree."""
    sections: Dict[str, List[str]] = {}
    top_files: List[str] = []
    for p in sorted(brand_dir.rglob("*")):
        if p.is_dir():
            continue
        rel = p.relative_to(brand_dir)
        parts = rel.parts
        if parts[0] == ".git" or p.name == ".DS_Store":
            continue
        if len(parts) == 1:
            top_files.append(str(rel))
        else:
            sections.setdefault(parts[0], []).append(str(rel))
    manifest = {
        "brand": brand_dir.name,
        "generatedAt": NOW,
        "fileCount": sum(len(v) for v in sections.values()) + len(top_files),
        "root": sorted(top_files),
    }
    for k in sorted(sections):
        manifest[k] = sorted(sections[k])
    write_json(brand_dir / "99-deploy" / "asset-manifest.json", manifest)


# --------------------------------------------------------------------------- #
# per-brand driver
# --------------------------------------------------------------------------- #
def process_brand(slug: str) -> Dict[str, int]:
    brand_dir = brand_path(slug)
    bj = brand_dir / "brand.json"
    if not bj.exists():
        print(f"  ! skip {slug}: no brand.json")
        return {}
    d = json.loads(bj.read_text(encoding="utf-8"))
    name = d["meta"]["name"]
    created: List[str] = []

    created += build_high_res(brand_dir)

    write_json(brand_dir / "brand-kit.json", build_brand_kit(slug, d))
    created.append("brand-kit.json")

    write_text(brand_dir / "06-connectors" / "README.md", connectors_readme(name, slug))
    created.append("06-connectors/README.md")
    created += claude_design_pack(brand_dir, name, slug, d)
    created += codex_pack(brand_dir, name, slug, d)
    created += replit_pack(brand_dir, name, slug, d)
    created += figma_pack(brand_dir, name, slug, d)
    created += canva_pack(brand_dir, name, slug, d)
    created += heygen_pack(brand_dir, name, slug, d)
    created += higgsfield_pack(brand_dir, name, slug, d)
    created += capcut_pack(brand_dir, name, slug, d)
    created += gamma_pointer(brand_dir, name)

    write_text(brand_dir / "README.md", repo_readme(name, slug, d))
    write_text(brand_dir / "CLAUDE.md", repo_claude_md(name, slug, d))
    write_text(brand_dir / "AGENTS.md", repo_claude_md(name, slug, d))  # mirror for Codex
    write_text(brand_dir / "LICENSE", repo_license(name))
    write_text(brand_dir / ".gitignore", repo_gitignore())

    # ship the additive generator inside each repo so it is self-rebuilding
    self_copy = brand_dir / "tools" / "generate_service_connectors.py"
    if self_copy.resolve() != Path(__file__).resolve():
        if not self_copy.exists() or self_copy.read_bytes() != Path(__file__).read_bytes():
            copy_png(Path(__file__), self_copy)

    rebuild_manifest(brand_dir)

    print(f"  ✓ {name:14s} — {len(created)} generated artifacts + manifest")
    return {"created": len(created)}


def main() -> None:
    targets = sys.argv[1:] or discover_brands()
    print(f"Service-connector generator · {NOW}")
    print(f"Mode: {'monorepo' if MONOREPO else 'single-brand'} · Pillow: {HAVE_PIL}")
    for slug in targets:
        print(f"- {slug}")
        process_brand(slug)
    print("Done.")


if __name__ == "__main__":
    main()
