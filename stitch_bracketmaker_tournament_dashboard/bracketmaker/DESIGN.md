---
name: BracketMaker
colors:
  surface: '#0c1324'
  surface-dim: '#0c1324'
  surface-bright: '#33394c'
  surface-container-lowest: '#070d1f'
  surface-container-low: '#151b2d'
  surface-container: '#191f31'
  surface-container-high: '#23293c'
  surface-container-highest: '#2e3447'
  on-surface: '#dce1fb'
  on-surface-variant: '#bbcabf'
  inverse-surface: '#dce1fb'
  inverse-on-surface: '#2a3043'
  outline: '#86948a'
  outline-variant: '#3c4a42'
  surface-tint: '#4edea3'
  primary: '#4edea3'
  on-primary: '#003824'
  primary-container: '#10b981'
  on-primary-container: '#00422b'
  inverse-primary: '#006c49'
  secondary: '#4cd7f6'
  on-secondary: '#003640'
  secondary-container: '#03b5d3'
  on-secondary-container: '#00424e'
  tertiary: '#f9bd22'
  on-tertiary: '#402d00'
  tertiary-container: '#ce9a00'
  on-tertiary-container: '#4a3500'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#6ffbbe'
  primary-fixed-dim: '#4edea3'
  on-primary-fixed: '#002113'
  on-primary-fixed-variant: '#005236'
  secondary-fixed: '#acedff'
  secondary-fixed-dim: '#4cd7f6'
  on-secondary-fixed: '#001f26'
  on-secondary-fixed-variant: '#004e5c'
  tertiary-fixed: '#ffdf9f'
  tertiary-fixed-dim: '#f9bd22'
  on-tertiary-fixed: '#261a00'
  on-tertiary-fixed-variant: '#5c4300'
  background: '#0c1324'
  on-background: '#dce1fb'
  surface-variant: '#2e3447'
typography:
  display:
    fontFamily: Plus Jakarta Sans
    fontSize: 48px
    fontWeight: '800'
    lineHeight: 56px
    letterSpacing: -0.03em
  display-mobile:
    fontFamily: Plus Jakarta Sans
    fontSize: 32px
    fontWeight: '800'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 32px
    fontWeight: '700'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-lg-mobile:
    fontFamily: Plus Jakarta Sans
    fontSize: 24px
    fontWeight: '700'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 20px
    fontWeight: '700'
    lineHeight: 28px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Plus Jakarta Sans
    fontSize: 16px
    fontWeight: '600'
    lineHeight: 24px
  body-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 26px
  body-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 22px
  body-sm:
    fontFamily: Plus Jakarta Sans
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 18px
  label-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 14px
    fontWeight: '600'
    lineHeight: 20px
    letterSpacing: 0.01em
  label-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 12px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.03em
  label-sm:
    fontFamily: Plus Jakarta Sans
    fontSize: 10px
    fontWeight: '700'
    lineHeight: 14px
    letterSpacing: 0.06em
  stat-display:
    fontFamily: Plus Jakarta Sans
    fontSize: 28px
    fontWeight: '800'
    lineHeight: 32px
    letterSpacing: -0.02em
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  gutter: 1.5rem
  gutter-mobile: 1rem
  margin: 2rem
  margin-mobile: 1rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2.5rem
---

## Brand & Style
The design system targets competitive gamers, tournament organizers, and passionate esports spectators who demand instant legibility, swift bracket navigation, and dynamic match tracking. The aesthetic balances high-precision technical instrument design with neon-lit arena excitement: restrained, immersive slate darkness punctured by energetic luminescence.

The overarching style is **Dark Cyber-Athletic Minimal**: deep void canvases, precise structural divider lines, subtle directional glow accents, and razor-sharp typographic telemetry. It rejects excessive skeuomorphic grit or bloated visual noise in favor of performance-optimized layout architecture, clean spatial pacing, and high-visibility status indicators.

## Colors
The palette leverages deep, low-luminance substrates paired with calibrated accent beacons:

- **Base Void (`#020617` - Slate 950):** Deep atmospheric backdrop maximizing contrast for match node links and text.
- **Surface Elevation (`#0f172a` - Slate 900):** Card nodes, floating headers, and modal overlays.
- **Borders & Dividers (`#1e293b` subtle, `#334155` active/interactive):** Micro-framing for nodes and data grids without visual clutter.
- **Primary Accent (`#10b981` - Emerald 500):** Live states, active matches, victorious team slots, and primary execution triggers.
- **Secondary Accent (`#06b6d4` - Cyan 500):** Seed ranks, bracket connector lines, secondary filters, and interactive highlights.
- **Tertiary Accent (`#fbbf24` - Amber 400):** Concluded outcomes, trophies, archived bracket status, and winner-bracket finals flags.
- **Destructive/Eliminated (`#f43f5e` - Rose 500):** Elimination status, forfeit indicators, and match dispute alerts.

## Typography
Plus Jakarta Sans provides high geometric legibility under intense dark-mode conditions. Tight negative tracking on display sizes conveys athletic immediacy, while numeric values and telemetry labels use semi-bold and bold weights for zero-ambiguity readability. Numerical scores and tournament seeds rely on proportional tabular figures (`tnum`) to maintain structural vertical alignment across bracket nodes and leaderboard matrices.

## Layout & Spacing
The layout architecture leverages an infinite-canvas panning coordinate space for tournament brackets alongside a 12-column responsive fluid grid for dashboard panels and tournament discovery directories.

- **Desktop (1200px+):** 12-column fluid grid, 2rem outer margins, 1.5rem gutters. Match trees render as horizontally interconnected stages with standardized column spans (280px minimum card widths).
- **Tablet (768px - 1199px):** 8-column layout, 1.5rem margins, 1rem gutters. Brackets support snap-to-round horizontal swiping.
- **Mobile (< 768px):** 4-column reflow, 1rem margins and gutters. Single-round carousel with quick-jump round tabs (e.g., "Round 1", "Quarterfinals", "Finals").

## Elevation & Depth
Elevation is maintained using surface tonal tiering combined with luminous edge glows rather than traditional drop shadows:

- **Level 0 (Canvas):** Pure `#020617` background.
- **Level 1 (Panels & Nodes):** Solid `#0f172a` bordered by a 1px crisp outline (`#1e293b`).
- **Level 2 (Hover & Active Match Nodes):** Border shifts to `#334155` with an ambient glow of `0 0 20px -5px rgba(6, 182, 212, 0.18)`.
- **Level 3 (Live Match & Overlays):** Border illuminates with `#10b981` accompanied by a localized phosphor glow: `0 0 24px -4px rgba(16, 185, 129, 0.25)`.
- **Modals & Drawers:** Deep overlay `#020617` at 85% opacity with an 8px backdrop blur, card frame surrounded by `#334155` and a soft ambient spread `0 20px 40px -15px rgba(0, 0, 0, 0.7)`.

## Shapes
Tournament cards, stat modules, and dashboard containers use `rounded-xl` (`1.5rem`) for a sleek, contemporary gaming hardware presence. Internal matchup team rows, form inputs, and interactive triggers use `rounded-lg` (`1rem`) or standard `rounded` (`0.5rem`). Badges, seed tags, and live status pills feature maximum capsule rounding (`rounded-full`) to immediately visually delineate metadata from bracket architecture.

## Components

### Matchup Nodes & Cards
- **Container:** Dual-slot card constructed with a `#0f172a` body, 1px `#1e293b` border, and `rounded-xl` corner radiuses.
- **Team Row:** Divided horizontally by a 1px `#1e293b` separator. Winner rows highlight text in `#ffffff` and prepend a 3px vertical emerald bar (`#10b981`) on the outer edge. Loser rows drop to text `#64748b`.
- **Score Indicators:** High-contrast tabular numbers housed in a monospace-styled square block at the card's right boundary.

### Buttons & Interactive Controls
- **Primary:** Filled Emerald-500 (`#10b981`) background, deep slate text (`#020617`), `font-bold`, with a cyan hover transition and subtle outer bloom (`box-shadow: 0 0 16px rgba(16, 185, 129, 0.35)`).
- **Secondary / Action Ghost:** Transparent base, 1px `#334155` border, white text, transitioning to `#1e293b` fill and `#06b6d4` border on hover.
- **Bracket Connector Lines:** SVG orthogonal paths styled with 2px stroke width in `#1e293b`; active live-path highlights illuminate to `#06b6d4` with an animated pulse.

### Status Pills & Badges
- **Live Match:** Capsule pill (`rounded-full`) with a glowing emerald beacon dot (`animate-pulse`), emerald-tinted translucent background (`rgba(16, 185, 129, 0.1)`), and `#10b981` text.
- **Completed:** Amber badge (`rgba(251, 191, 36, 0.1)` fill, `#fbbf24` text and micro-trophy icon).
- **Seed Chips:** Dark slate capsule (`#1e293b`), `#94a3b8` label text, `label-sm` uppercase styling.

### Input Fields & Search
- Surface in `#0f172a`, surrounded by a 1px `#1e293b` border. Focus shifts the border to `#06b6d4` with a focused inner-ring aura (`ring-1 ring-cyan-500/50`). Text rendered in high-contrast `#f8fafc`.

### Stat Tiles & Leaderboards
- High-contrast modular tiles featuring uppercase tracked sub-labels (`#64748b`), paired with oversized `stat-display` figures in bright white (`#f8fafc`) accented by vertical indicator micro-bars in emerald or cyan.