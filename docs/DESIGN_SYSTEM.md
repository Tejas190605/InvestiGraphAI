# InvestiGraph AI — Design System & Visual Specification (Phase 13.5)

## Overview
InvestiGraph AI is a high-density, professional digital evidence correlation workbench. Its visual design system is engineered for analytical depth, precision, evidence provenance, and trust.

---

## 1. Surface Level Architecture (Reducing Card Overuse)

To eliminate unnecessary rounded boxes ("SaaS slop"), InvestiGraph AI strictly enforces **three surface levels**:

- **Level 0 (Canvas):** `#07090e` — Main application background canvas.
- **Level 1 (Major Surface):** `#0d1117` — Workspace panels, sidebar, table containers, header banners.
- **Level 2 (Interactive Panel):** `#131922` — Selected detail cards, modal dialogs, slide-out inspector drawers.

### Card Usage Policy (When NOT to use a card)
- **Do NOT** place every metric or stat inside a standalone floating card.
- Use line separators (`border-white/10`), whitespace, monospace headers, and aligned columns instead of boxed cards.
- If removing a container's border leaves the layout readable, remove the container.

---

## 2. Color Tokens

### Palette Values
- **Canvas (`--bg-canvas`):** `#07090e`
- **Surface (`--bg-surface`):** `#0d1117`
- **Panel (`--bg-panel`):** `#131922`
- **Elevated (`--bg-elevated`):** `#1a2230`
- **Accent Primary (`--accent-primary`):** `#3dd3b2` (Electric Mint)
- **Borders (`--border-subtle`):** `rgba(255, 255, 255, 0.07)`

### Status Badges
- **Confirmed / Success:** `#10b981` (Emerald)
- **Pending / Warning:** `#f59e0b` (Amber)
- **High Risk / Error:** `#f43f5e` (Rose)
- **Informational / Code:** `#0ea5e9` (Sky Blue)

---

## 3. Precision Typography System

- **UI Font (`Inter`):** Used for human-readable navigation labels, titles, prose, and button controls.
- **Technical Monospace (`JetBrains Mono`):** Used for:
  - Case Codes (`CASE-001`)
  - Entity IDs (`ENT-0007`)
  - Evidence IDs (`EVD-0001`)
  - SHA-256 Hashes (`a1b2c3d4...`)
  - IP Addresses (`192.168.1.1`)
  - Match Rules (`EXACT_NORM`)
  - Anomaly Scores (`87.4%`)
  - Timestamps (`2026-08-25T15:30:00Z`)

---

## 4. Navigation & App Chrome

### Persistent Analyst Sidebar
- Quieter contrast than working area (`#0d1117`).
- Active navigation item indicated by a sharp 2px left border (`border-l-2 border-[#3dd3b2] bg-[#3dd3b2]/10`).
- Workspace groupings: `WORKSPACE`, `SYSTEM DIAGNOSTICS`.
- Integrated `Cmd + K` Command Palette trigger.

### Command Palette (`Cmd + K` / `Ctrl + K`)
- Instant keyboard navigation across all 9 case workspace modes.
- Keyboard shortcut hints displayed (`⌘K`, `Esc`, `/`, `G`, `E`, `N`, `A`, `F`, `R`).

---

## 5. Master/Detail & Inspector Patterns

- All data tables link directly into slide-out `InspectorDrawer` panels (`380px`-`480px` responsive drawer).
- Uniform drawer sections: Header, Status, Primary Specifications, Technical Identifiers, Provenance Links, Action Controls.

---

## 6. Grounded AI Copilot (3-Column Layout)

- **Column 1:** Conversation Threads Sidebar.
- **Column 2:** Grounded Chat Thread with streaming message states.
- **Column 3:** Evidence Sources Panel displaying inline citation chips (`[ENT-0007]`, `[EVD-0004]`). Clicking any citation opens its raw record provenance in the inspector drawer.

---

## 7. Data Visualization & Micro-Interactions

- All Recharts charts (Timeline velocity, Centrality distributions) use `#0d1117` background tooltips with `11px` JetBrains Mono text.
- 1-click copy buttons for SHA-256 hashes with temporary "Copied" feedback state.
- Keyboard accessibility: Restrained `2px #3dd3b2` focus ring.

---

## 8. Verification & Standards Compliance

- Clean compilation under Next.js 15.
- Zero TypeScript `tsc` errors.
- 106 passing backend `pytest` tests.
- Zero `git diff --check` whitespace warnings.
