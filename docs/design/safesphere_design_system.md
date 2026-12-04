---
name: "SafeSphere — Civic Emergency Design System"
description: "Calm, high-contrast public-service design system for SafeSphere, a community disaster preparedness, response, and recovery portal for Punjab, India."
---

## Overview

SafeSphere is a community disaster preparedness, response, and recovery web application for Punjab, India, serving Citizens, Volunteers, and Admins—including people on low-end phones and those experiencing high stress during emergencies.

The design system embodies a **calm, trustworthy public-service portal** aesthetic: high contrast, plain language, generous whitespace, crisp 8px rounded corners, and subtle elevation. It strictly avoids decorative gradients, glassmorphism (`backdrop-blur`), emojis, and stock-photo clichés. Every severity and status indicator pairs color with an explicit icon and text label so information is never conveyed by color alone.

## Colors

The palette is anchored in a deep civic navy (`#12304A`) for institutional trust, paired with an accent teal (`#0F7B8A`) for preparedness and secondary actions, and an emergency red (`#C62828`) reserved exclusively for SOS controls and critical alerts.

- **Primary (`#12304A`) & Surface (`#F5F7F9` / `#FFFFFF`):** High-contrast light-mode foundation with deep charcoal text (`#1B2733`) for effortless scanning in bright sunlight or stressful conditions.
- **Accent Teal (`#0F7B8A`):** Used for preparedness guides, volunteer coordination, and informational highlights.
- **Emergency Red (`#C62828`):** Strictly reserved for the always-visible SOS button and Critical severity alerts.
- **Severity & Status Roles:**
  - Severity: Low (`#2E7D32`), Medium (`#B26A00`), High (`#D84315`), Critical (`#C62828`), each paired with a soft tinted container and high-contrast text.
  - Status: Pending (neutral grey), Under review (teal), Responding (navy), Resolved (green).

```yaml
colors:
  primary: "#12304A"
  on-primary: "#FFFFFF"
  primary-container: "#E9F1FF"
  on-primary-container: "#12304A"
  accent: "#0F7B8A"
  on-accent: "#FFFFFF"
  accent-container: "#D3F7FF"
  on-accent-container: "#00363E"
  emergency: "#C62828"
  on-emergency: "#FFFFFF"
  emergency-container: "#FFEDEA"
  on-emergency-container: "#690007"
  surface: "#F5F7F9"
  surface-card: "#FFFFFF"
  surface-muted: "#EFF1F3"
  on-surface: "#1B2733"
  on-surface-muted: "#43474D"
  outline: "#C3C7CE"
  outline-subtle: "#DFE2EA"
  severity-low: "#2E7D32"
  on-severity-low: "#FFFFFF"
  severity-low-container: "#E8F5E9"
  on-severity-low-container: "#003909"
  severity-medium: "#B26A00"
  on-severity-medium: "#0F0F0F"
  severity-medium-container: "#FFEEE0"
  on-severity-medium-container: "#492900"
  severity-high: "#D84315"
  on-severity-high: "#080808"
  severity-high-container: "#FFEDE8"
  on-severity-high-container: "#601400"
  severity-critical: "#C62828"
  on-severity-critical: "#FFFFFF"
  severity-critical-container: "#FFEDEA"
  on-severity-critical-container: "#690007"
  status-pending: "#5A5F65"
  status-pending-container: "#EFF1F3"
  on-status-pending-container: "#2C3136"
  status-review: "#0F7B8A"
  status-review-container: "#D3F7FF"
  on-status-review-container: "#00363E"
  status-responding: "#12304A"
  status-responding-container: "#E9F1FF"
  on-status-responding-container: "#12304A"
  status-resolved: "#2E7D32"
  status-resolved-container: "#E8F5E9"
  on-status-resolved-container: "#003909"
```

## Typography

Headings use **Plus Jakarta Sans** for clear, approachable civic authority. Body copy, form labels, and data readouts use **Inter** for high legibility on low-resolution mobile screens. All numeric counts and timestamps use tabular figures (`tabular-nums`).

Icons: Bootstrap Icons

```yaml
typography:
  display-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 44px
    fontWeight: 700
    lineHeight: 52px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 30px
    fontWeight: 700
    lineHeight: 38px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: 0px
  title-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-md:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  label-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.2px
```

## Layout & Spacing

The layout uses a responsive **12-column container grid** (max-width `1200px` on desktop `1440px` viewports, fluid full-width with `16px` horizontal padding on `360px`–`390px` mobile viewports). Spacing follows a strict `8px` base unit (`4px` half-step for tight icon-label pairs). Generous vertical breathing room separates sections so stressed users can scan one block at a time without visual crowding.

- **Desktop (1440px):** Top navbar with inline links, SOS button pinned to the top-right action cluster, two-column hero, 4-column count tiles, 3-column Prepare/Respond/Recover cards, and full-width latest alerts list group.
- **Mobile (360px–390px):** Collapsible navbar menu toggle, full-width stacked hero, 2x2 count tile grid, single-column stacked cards, and a fixed bottom-right SOS button with safe bottom padding on the page so content is never obscured.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 24px
```

## Elevation & Depth

Hierarchy relies on clean tonal separation—white cards (`#FFFFFF`) resting on the light cool-grey page canvas (`#F5F7F9`)—reinforced by crisp `1px` borders (`#DFE2EA`) and subtle, diffused ambient shadows (`0 1px 3px rgba(18, 48, 74, 0.08)`). No heavy drop shadows, no `backdrop-blur`, and no gradients.

## Shapes

All interactive controls, cards, alerts, list groups, and form fields use a consistent **8px** corner radius (`rounded`), with `4px` for compact inner badges and `9999px` reserved only for status indicator pills if needed.

```yaml
rounded:
  sm: 4px
  DEFAULT: 8px
  md: 8px
  lg: 12px
  full: 9999px
```

## Motion & Micro-interaction

Motion is restrained, fast, and respectful of low-end devices and `prefers-reduced-motion`. Only `color`, `background-color`, `border-color`, and `opacity` transition on hover/focus (`120ms ease-out`). No decorative loops, bouncing badges, or layout-shifting animations.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone:** Calm, direct, plain-spoken public service. Avoid bureaucratic jargon and dramatic hype. Write for someone reading quickly on a small phone during a flood or power outage.
- **Capitalisation:** Sentence case for headings, buttons, badges, and alerts (e.g., "Report an emergency", "Read safety guides"). Only the brand name ("SafeSphere") and proper nouns ("Punjab", "Wards 5 and 6") are capitalised.
- **Do's and Don'ts:**
  - **Do** pair every severity and status color with a Bootstrap-style outline icon and a clear text label.
  - **Do** keep button labels action-oriented and concise ("Report an emergency", "Read safety guides", "SOS").
  - **Don't** use gradients, glassmorphism (`backdrop-blur`), emojis, or stock-photo clichés.
  - **Don't** use emergency red (`#C62828`) for anything other than SOS actions and Critical alerts.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Alert** → `@components/alert.html` — `alert-info`
- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **List** → `@components/list.html` — `list-single`, `list-two-line`, `list-leading-icon`, `list-trailing-action`, `list-interactive`, `list-interactive-2`
