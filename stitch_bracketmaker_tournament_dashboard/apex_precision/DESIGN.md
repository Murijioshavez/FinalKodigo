---
name: Apex Precision
colors:
  surface: '#faf8ff'
  surface-dim: '#d2d9f4'
  surface-bright: '#faf8ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f2f3ff'
  surface-container: '#eaedff'
  surface-container-high: '#e2e7ff'
  surface-container-highest: '#dae2fd'
  on-surface: '#131b2e'
  on-surface-variant: '#3d4a42'
  inverse-surface: '#283044'
  inverse-on-surface: '#eef0ff'
  outline: '#6d7a72'
  outline-variant: '#bccac0'
  surface-tint: '#006c4a'
  primary: '#006948'
  on-primary: '#ffffff'
  primary-container: '#00855d'
  on-primary-container: '#f5fff7'
  inverse-primary: '#68dba9'
  secondary: '#006780'
  on-secondary: '#ffffff'
  secondary-container: '#76dcff'
  on-secondary-container: '#006077'
  tertiary: '#825100'
  on-tertiary: '#ffffff'
  tertiary-container: '#a36700'
  on-tertiary-container: '#fffbff'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#85f8c4'
  primary-fixed-dim: '#68dba9'
  on-primary-fixed: '#002114'
  on-primary-fixed-variant: '#005137'
  secondary-fixed: '#b7eaff'
  secondary-fixed-dim: '#6cd3f7'
  on-secondary-fixed: '#001f28'
  on-secondary-fixed-variant: '#004e61'
  tertiary-fixed: '#ffddb8'
  tertiary-fixed-dim: '#ffb95f'
  on-tertiary-fixed: '#2a1700'
  on-tertiary-fixed-variant: '#653e00'
  background: '#faf8ff'
  on-background: '#131b2e'
  surface-variant: '#dae2fd'
typography:
  display-lg:
    fontFamily: Space Grotesk
    fontSize: 48px
    fontWeight: '700'
    lineHeight: 56px
    letterSpacing: -0.03em
  display-lg-mobile:
    fontFamily: Space Grotesk
    fontSize: 32px
    fontWeight: '700'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-xl:
    fontFamily: Space Grotesk
    fontSize: 36px
    fontWeight: '700'
    lineHeight: 44px
    letterSpacing: -0.02em
  headline-xl-mobile:
    fontFamily: Space Grotesk
    fontSize: 26px
    fontWeight: '700'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-lg:
    fontFamily: Space Grotesk
    fontSize: 28px
    fontWeight: '600'
    lineHeight: 36px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Space Grotesk
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Space Grotesk
    fontSize: 16px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: 0em
  body-lg:
    fontFamily: Hanken Grotesk
    fontSize: 18px
    fontWeight: '400'
    lineHeight: 28px
    letterSpacing: -0.01em
  body-md:
    fontFamily: Hanken Grotesk
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
    letterSpacing: 0em
  body-sm:
    fontFamily: Hanken Grotesk
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
    letterSpacing: 0.01em
  label-md:
    fontFamily: JetBrains Mono
    fontSize: 13px
    fontWeight: '500'
    lineHeight: 18px
    letterSpacing: 0.02em
  label-sm:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: '500'
    lineHeight: 14px
    letterSpacing: 0.04em
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  gutter: 1.25rem
  gutter-mobile: 0.75rem
  margin: 2rem
  margin-mobile: 1rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2.5rem
---

## Brand & Style

This design system delivers an elite, competitive tournament interface combining esports precision with modern enterprise SaaS clarity. The aesthetic merges **Modern Corporate** structure with **High-Contrast Tech Minimalist** accents, rejecting overly dark "gamer cliché" tropes in favor of daylight clarity, laser-sharp hierarchies, and electric vitality. 

Targeted at tournament organizers, broadcast directors, and competitive players, the interface evokes calm authority, rigorous fairness, and high-stakes excitement. Micro-surfaces are clean, tactile, and engineered to present dense bracket trees, live seed states, and score updates with zero visual friction.

## Colors

The palette balances clean slate foundation tones with high-energy competitive signals:

- **Primary (`#059669` - Emerald 600 / `#10b981` Emerald 500):** Anchors winning paths, advancing nodes, active matches, and key call-to-actions.
- **Secondary (`#0891b2` - Cyan 600):** Designates live telemetry, active streams, brackets in play, and interactive match connectors.
- **Tertiary (`#f59e0b` - Amber 500):** Reserved exclusively for champions, trophy pods, podium placements, and grand finals markers.
- **Neutral (`#0f172a` - Slate 900):** Drives razor-sharp text contrast, resting borders (`#cbd5e1`), container fills (`#f1f5f9`), and primary canvas background (`#f8fafc`).

### Surface Architecture
- **Base Canvas:** `#f8fafc` (Slate 50)
- **Layer 1 Surface (Cards, Bracket Nodes):** `#ffffff` (Pure White)
- **Layer 2 Recessed/Header Fills:** `#f1f5f9` (Slate 100)
- **Layer 3 Active/Hover Highlights:** `#ecfdf5` (Emerald 50)
- **Structural Dividers:** `#e2e8f0` (Slate 200) to `#cbd5e1` (Slate 300)

## Typography

The type ecosystem relies on three deliberate typefaces:
1. **Space Grotesk:** Headlines, bracket stage banners, and tournament metrics. Its mechanical geometric structure injects technical vigor without sacrificing readability.
2. **Hanken Grotesk:** Primary UI copy, metadata, competitor rosters, and dialogs. Neutral, exceptionally legible at small sizes, and sharp under high pixel densities.
3. **JetBrains Mono:** Seed indices (`#01`, `SEEDED 4th`), live match timers, score readouts (`2 - 1`), and bracket progression states. Monospacing ensures scores and timers never create layout shifts as numbers tick.

## Layout & Spacing

The canvas is driven by an 8pt dynamic spatial grid.

### Breakpoints & Canvas Formats
- **Desktop (1280px+):** Fluid canvas for tournament pan-and-zoom bracket trees with locked sidebar navigation and 12-column layout for dashboard metrics (`margin: 2rem`, `gutter: 1.25rem`).
- **Tablet (768px - 1279px):** Adaptive tree with horizontally swipeable tournament rounds or tabbed brackets (`Quarterfinals`, `Semifinals`, `Grand Finals`).
- **Mobile (<768px):** Single-column stacked match-cards with sticky round selector chips (`margin-mobile: 1rem`, `gutter-mobile: 0.75rem`).

### Tournament Tree Specific Spacing
- Vertical spacing between match nodes scales predictably: Round 1 uses `space-md` gaps; subsequent rounds double the vertical center-to-center distance to maintain straight horizontal SVG connector paths.
- Match connectors use a rigid 2px stroke aligned to grid lines with `space-sm` terminal radius bends.

## Elevation & Depth

Visual depth avoids heavy dark cast shadows, maintaining an ethereal, ultra-crisp daylight feel through layered surfaces, hairline borders, and tinted ambient diffusion:

- **Level 0 (Canvas):** Pure `#f8fafc`. Unshadowed.
- **Level 1 (Bracket Match Cards, Table Rows):** `#ffffff` surface, 1px solid `#e2e8f0` border, `0 1px 3px 0 rgba(15, 23, 42, 0.05), 0 1px 2px -1px rgba(15, 23, 42, 0.05)`.
- **Level 2 (Active Match Node, Flyout Quickview):** `#ffffff` surface, 1px solid `#cbd5e1`, `0 4px 6px -1px rgba(15, 23, 42, 0.07), 0 2px 4px -2px rgba(15, 23, 42, 0.05)`.
- **Level 3 (Modals, Seeding Drawers, Floating Controls):** `#ffffff` surface, 1px solid `#cbd5e1`, `0 20px 25px -5px rgba(15, 23, 42, 0.08), 0 8px 10px -6px rgba(15, 23, 42, 0.04)`.
- **Active State Highlights:** When a match is live or hovered, replace neutral shadow with an emerald-tinted diffusion: `0 0 0 1px #059669, 0 4px 14px 0 rgba(5, 150, 105, 0.18)`. Champion pods use amber-tinted diffusion: `0 0 0 1px #f59e0b, 0 4px 14px 0 rgba(245, 158, 11, 0.22)`.

## Shapes

The design uses `roundedness: 2` (Base: `0.5rem` / 8px). 

- Standard inputs, buttons, and match sub-items feature precise 8px corners.
- Major containers, bracket pods, and modal overlays adopt `rounded-lg` (`1rem` / 16px).
- Status indicators, seed tags, and live pills utilize full radius pills to contrast against structured rectangular bracket nodes.

## Components

### Buttons
- **Primary:** Background `#059669`, text `#ffffff`, hover `#047857`, active `#065f46`. Crisp font weight 600, padding `space-sm` `space-md`.
- **Secondary:** Surface `#ffffff`, border 1px solid `#cbd5e1`, text `#0f172a`. Hover brings surface `#f8fafc` and border `#94a3b8`.
- **Live / Stream Action:** Background `#0891b2`, text `#ffffff`, hover `#0e7490`.
- **Trophy / Finals CTA:** Amber gradient accent from `#f59e0b` to `#d97706`, text `#ffffff`.

### Match Cards (Bracket Nodes)
- Composed of two stacked participant slots wrapped in a single `rounded-lg` container with a 1px `#e2e8f0` outer border.
- The winning slot features an emerald left border stripe (`3px solid #059669`), text weight bold (`#0f172a`), and Emerald-50 tint behind the score box.
- The eliminated slot falls back to `#64748b` text with muted score background `#f1f5f9`.
- Live match nodes pulse with a small Cyan 600 dot adjacent to the match identifier (`label-sm`).

### Chips & Badges
- **Live Tag:** Pill-shaped, background `#ecfeff` (Cyan 50), text `#0891b2`, 1px border `#a5f3fc`. Includes a 6px breathing cyan dot.
- **Champion Badge:** Pill-shaped, background `#fffbeb` (Amber 50), text `#b45309`, 1px border `#fde68a`.
- **Seed Tag:** Monospaced label, background `#f1f5f9`, text `#475569`, `rounded-sm`.

### Form Inputs & Filters
- **Text Inputs:** Height 40px, pure white surface, 1px `#cbd5e1` border, 8px radius. Active focus: ring `2px solid #059669` with offset `0px`.
- **Checkboxes & Radios:** Emerald-600 active fill, crisp white check/circle marker, slate-300 resting border.

### Tables (Standings & Swiss Rounds)
- Header row `#f8fafc`, typography `label-sm` uppercase tracking `#64748b`.
- Alternating or bordered rows with subtle bottom divider `#f1f5f9`. Hover row highlights with `#f8fafc`.