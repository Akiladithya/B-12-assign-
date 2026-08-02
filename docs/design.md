# Product Design & Theme Specification - The Lenny Growth Assistant

This document details the visual style system, design tokens, typography, layouts, and responsive details of the frontend application.

---

## 1. Visual Aesthetics & Design System
The Lenny Growth Assistant uses a dark theme. It features dark slate backgrounds, glassmorphic cards, and vibrant violet highlights.

---

## 2. Design Tokens

### A. Color Palette
- **Primary Background**: HSL Slate-950 (`#020617`).
- **Sidebar Background**: HSL Slate-900 (`#0f172a`).
- **Cards / Panels**: HSL Slate-800 (`#1e293b`) with opacity layers.
- **Accents**:
  - Violet-600 (`#7c3aed`): Primary buttons and active highlights.
  - Violet-500 (`#8b5cf6`): Hover highlights.
  - Emerald-500 (`#10b981`): Healthy connections.
  - Rose-500 (`#f43f5e`): Offline indicators / database unavailable banners.

### B. Typography
- **Primary Sans Font**: *Inter* (Google Fonts) - Clean, highly readable for message bubbles and code logs.
- **Display Font**: *Outfit* (Google Fonts) - Geometric and premium, used for page titles, headers, and section headings.

---

## 3. UI Patterns & Custom Styles

### A. Glassmorphism Panels
Used for input boxes and floating overlays:
- Background: `rgba(15, 23, 42, 0.6)`
- Blur: `backdrop-filter: blur(12px)`
- Border: `1px solid rgba(255, 255, 255, 0.05)`

### B. Glassmorphism Cards
Used for chat bubbles and sidebar selection items:
- Background: `rgba(30, 41, 59, 0.4)`
- Blur: `backdrop-filter: blur(8px)`
- Border: `1px solid rgba(255, 255, 255, 0.03)`
- Transition: `all 0.2s cubic-bezier(0.4, 0, 0.2, 1)`
- Hover state: `background: rgba(30, 41, 59, 0.6)`, border color changes to violet.

---

## 4. Micro-Animations & Motion
1. **Pulse Loading**: Subtle pulse animation on text placeholders while Lenny is thinking (`@keyframes pulse-subtle`).
2. **Fade-In Entry**: Message bubbles and split-screen columns animate onto the page using a smooth ease-out scaling function (`@keyframes fade-in`).
3. **Active Scale Scaledown**: Interactive buttons shrink slightly on click (`active:scale-[0.98]`) to provide tactile tactile feedback.
