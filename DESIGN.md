# Swarmie — DESIGN.md

The full token system lives in `frontend/src/styles/tokens.css` (OKLCH, locked). This file summarizes it so design work stays on-system. **Never inline raw colors — reference tokens by name.**

## World
A hundred threads, one per person, moving through an idea until some of them stop. The outlook
(`OutlookView.vue`, and `RaiseView.vue` for investors) is the product and the picture on every page that sells it. Everything around it is calm.

## Color (OKLCH, see tokens.css)
- **Paper:** white, with pale teal `--paper-2/3/4` steps. **Ink:** near-black teal.
- **Accent (`--accent`, deep teal):** actions, and people who carry on.
- **`--hot` (coral):** people who stop. Never decoration.
- **`--warn` / `--live`:** risk labels and good results in the memo.

## Logo
Three threads draw an S: two carry on, the coral one stops. It is defined once in `src/lib/logo.js`. Use
`BrandLogo.vue` on pages and run `node scripts/logo.mjs` to regenerate the files in `/public`. Browser tabs use
a simpler two-thread version on a teal tile. Don't recolour, rotate or outline it.

## Typography
Hanken Grotesk throughout. Headlines are large, tight and semibold. Body is 16px, small text never below 13px.

## Space / radius / motion
- 4pt scale `--space-1..11`. Radii `--radius-sm..pill`.
- Eases: `--ease-out` (default), `--ease-in`, `--ease-in-out`. Durations `--dur-fast/base/slow`. Animate transform/opacity only. `prefers-reduced-motion` already collapses motion globally in tokens.css.

## Responsive (web / tablet / mobile — all three required)
- Breakpoints in use: ≥1024 web · 768–1024 tablet/iPad · <768 mobile (test 320/375/414/768).
- `html, body { overflow-x: clip }` already set. Image-bearing grid tracks use `minmax(0,1fr)`. No two-line buttons/links. Display headers `overflow-wrap: anywhere; min-width:0`.

## Evidence
Behaviours and company cases live in `frontend/src/data/library.json`, each with a source link and, for
research, how strong it is. A review picks from the library and can never add to it. Check a source before
adding an entry, and keep one company that stopped and one that got past it for every reason.

## Hard bans (impeccable + brand)
No gradient text · no glassmorphism-by-default · no side-stripe accent borders · no hero-metric template · no identical card-grid triples · no em dashes · no invented metrics (every number on the page must be real).
