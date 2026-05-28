export const tokens = {
  "color": {
    "primary": "#123B87",
    "secondary": "#29B7D3",
    "accent": [
      "#56C9E8",
      "#0F2752"
    ]
  },
  "typography": {
    "display": "Sora",
    "body": "IBM Plex Sans",
    "mono": "IBM Plex Mono"
  },
  "motion": {
    "easing": "cubic-bezier(0.2, 0.8, 0.2, 1)",
    "durations": {
      "fast": "150ms",
      "normal": "250ms",
      "slow": "450ms"
    },
    "principles": [
      "Objects align to grid before they move.",
      "Motion should feel sequenced, not elastic.",
      "Use directional reveals to reinforce architecture."
    ]
  }
} as const;
