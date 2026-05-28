# TGF Gamma Templates

These templates translate the TGF brand platform into Gamma's supported creation formats.

## Formats
- `presentation`: 16:9 deck template
- `document`: A4 client document template
- `webpage`: responsive webpage template
- `social-square`: 1x1 social template
- `social-carousel`: 4x5 social/carousel template
- `social-story`: 9x16 story/reel template

Use `tools/gamma_sync.py` from the workspace root to generate live Gamma outputs through the API.

## Cover Assets
Each Gamma format includes generated cover assets under `assets/covers/<format>/`. Every format has Portuguese and English PNG covers for these logo variants: `primary`, `horizontal`, `stacked`, `mark`, `favicon`, `social-avatar`, `inverse`, `mono-black`, `mono-white`. Use `horizontal` as the default cover and choose the other variants for logo-system review, section transitions, or alternate client-ready openings.
