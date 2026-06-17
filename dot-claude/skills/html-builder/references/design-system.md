# Andes Design System — CSS Tokens

Source: `@andes/common` — Andes X theme (restyle), `tokens.css` 2026-01.

---

## Font

```css
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
```

Primary stack: `'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif`

---

## Color Tokens

```css
:root {
  /* ── Brand ── */
  --brand-yellow: #ffe600;   /* MercadoPago navbar / brand accent */
  --brand-blue:   #434ce4;   /* primary interactive / accent (blue-700) */

  /* ── Text ── */
  --text-primary:   #282834; /* gray-900 */
  --text-secondary: #646587; /* gray-700 */
  --text-disabled:  #9c9ebf; /* gray-500 */
  --text-accent:    #434ce4;
  --text-inverse:   #ffffff;

  /* ── Backgrounds ── */
  --bg-primary:   #ffffff;   /* cards, panels */
  --bg-secondary: #f4f5f9;   /* page background (gray-100) */
  --bg-overlay:   rgba(40, 40, 52, 0.6);

  /* ── Surfaces (interactive states) ── */
  --surface-hover:  #f4f5f9;
  --surface-active: #e7e9f3;

  /* ── Borders ── */
  --border-primary:  #d0d4e6; /* cards, dividers (gray-300) */
  --border-accent:   #434ce4;
  --border-disabled: #b5b9d4;

  /* ── Feedback ── */
  --positive-loud:  #1f8923; --positive-quiet:  #defade;
  --caution-loud:   #d74009; --caution-quiet:   #ffedc7;  /* orange — pending, soft alerts */
  --negative-loud:  #9e0015; --negative-quiet:  #ffe5e9;  /* dark red — errors, rejections */
  --neutral-loud:   #646587; --neutral-quiet:   #e7e9f3;
  --info-loud:      #434ce4; --info-quiet:      #e9f1ff;
  /* Semantic note: caution (#d74009) = orange-red, use for warnings and pending states.
     negative (#9e0015) = dark red, use for errors and hard failures. They are visually
     close — always pair with a label or icon to avoid ambiguity. */

  /* ── Gray scale ── */
  --gray-100: #f4f5f9;
  --gray-200: #e7e9f3;
  --gray-300: #d0d4e6;
  --gray-400: #b5b9d4;
  --gray-500: #9c9ebf;
  --gray-600: #8788ab;
  --gray-700: #646587;
  --gray-800: #434565;
  --gray-900: #282834;
}
```

---

## Spacing

```css
:root {
  --sp-2:  2px;  --sp-4:  4px;  --sp-6:  6px;  --sp-8:  8px;
  --sp-12: 12px; --sp-16: 16px; --sp-20: 20px; --sp-24: 24px;
  --sp-32: 32px; --sp-40: 40px; --sp-48: 48px; --sp-56: 56px;
  --sp-64: 64px; --sp-72: 72px; --sp-80: 80px;
}
```

---

## Border Radius

```css
:root {
  --r-4:    4px;
  --r-6:    6px;
  --r-8:    8px;    /* buttons compact, tags */
  --r-12:   12px;   /* buttons default, inputs */
  --r-16:   16px;
  --r-20:   20px;   /* cards, containers */
  --r-full: 9999px; /* pills, badges */
}
```

---

## Shadows

```css
:root {
  --shadow-low:  0 2px 4px 0 rgba(40, 40, 52, 0.1);  /* cards elevated */
  --shadow-high: 0 8px 12px 0 rgba(40, 40, 52, 0.1); /* modals, dropdowns */
}
```

---

## Typography

```css
:root {
  --font:   'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --fs-10: 0.625rem; --fs-12: 0.75rem;  --fs-14: 0.875rem; --fs-16: 1rem;
  --fs-18: 1.125rem; --fs-20: 1.25rem;  --fs-24: 1.5rem;   --fs-28: 1.75rem;
  --fs-32: 2rem;     --fs-40: 2.5rem;   --fs-48: 3rem;     --fs-56: 3.5rem;
}
```

| px | Role | Weight |
|----|------|--------|
| 12 | Captions, timestamps, labels | 400–600 |
| 14 | Body default | 400 |
| 16 | Lead text, sub-headings | 400–600 |
| 18 | Card titles | 600 |
| 20 | Section headers | 600–700 |
| 24 | Page sub-titles | 700 |
| 28–32 | Page titles / headings | 700 |
| 40–56 | Display / hero | 700 |

Weights: 400 Regular · 600 Semibold · 700 Bold
Line heights: body 1.25–1.35 · headings 1.1–1.25

---

## UX Patterns for Reports

### Card
- Background `var(--bg-primary)` · border `1px solid var(--border-primary)` · border-radius `var(--r-20)`
- Default padding 24px · no shadow (border provides visual separation)
- Use `var(--shadow-low)` only for elevated/floating cards

### Status Badge / Pill
- Border-radius `var(--r-full)` · font-size 12–14px · font-weight 600
- **Loud** (high-contrast): bg = `*-loud`, text white → for critical/clear status
- **Quiet** (subtle): bg = `*-quiet`, text = `*-loud` → for inline/secondary status
- Colors: `positive` (green) · `negative` (red) · `caution` (orange) · `neutral` (gray) · `info` (blue)

### Tables
- Header: bg `var(--bg-secondary)` · text `var(--text-secondary)` · 12px · uppercase · font-weight 600
- Body rows: bg white · bottom border `var(--border-primary)` · hover bg `var(--surface-hover)`
- Cell padding: 12–16px vertical, 16–24px horizontal

### KPI / Metric Cards
- Large number: 28–40px bold · secondary label: 14px `var(--text-secondary)`
- Positive delta → `var(--positive-loud)` · negative delta → `var(--negative-loud)`

### Page Layout
- Page background: `var(--bg-secondary)` (`#f4f5f9`)
- Max content width: 1200px centered · horizontal padding 24–32px
- Section gap: 24–32px · card grid gap: 16–24px

### Navbar (always)
- Background `var(--brand-yellow)` · MP logo height 28px · sticky top · padding 0 24px · height 56px
