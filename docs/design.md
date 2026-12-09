# Kestrel Home — design system and direction

## Direction: Warm Ledger

Kestrel Home is an internal operations workspace, not a marketing site. The interface is designed to feel like a well-kept service ledger: warm paper surfaces, precise hairline rules, charcoal type, and a single petrol accent reserved for the routing action and active state.

The job of the primary screen is to move one request from intake to an informed human decision. Every layout choice supports that job.

### Design axes

| Axis | Choice | Reason |
|---|---|---|
| Theme | Warm neutral, light-first | Long shifts and dense text are easier on warm off-white than on a cold grey or a dark console. Petrol carries brand and action; amber and green appear only as status. |
| Hero archetype | Editorial statement, not a marketing hero | The overview opens with a plain product promise and two useful actions, then moves directly into workspace status and workflow. |
| Navigation | Persistent left rail, off-canvas drawer below 980px | Five real destinations need a stable home. The rail collapses into a drawer with focus handling rather than shrinking into unreadable icons. |
| Section rhythm | Quiet bands separated by rules, not cards inside cards | The page reads from promise to status to workflow to routing set. Hairline rules create hierarchy without decorative containers. |
| Card character | Flat warm surfaces with 1px borders and a barely-there shadow | Panels separate operational content while keeping the interface calm. No glassmorphism, no floating gradient cards. |
| Button shape | 8px radius, 42px height, solid petrol primary | Precise and touch-friendly. One primary action per view. |
| Type voice | Serif display for headings, humanist sans for UI | The serif gives Kestrel an identity that does not read as a generated dashboard. It is used only at page scale; controls and body stay in the sans stack. |
| Imagery | None; line icons only | The product has no imagery to show. Inline Lucide-style SVG icons keep the interface consistent and avoid external requests under the CSP. |
| Motion level | Minimal / functional | A 180ms view entrance and 180ms result entrance explain state changes. Loading skeletons, dot pulses, and focus transitions only. All motion collapses under `prefers-reduced-motion`. |
| Density | Balanced | Enough whitespace to scan quickly, compact enough for an operations desk to show intake and result together at 1280px. |

## Content and information architecture

- **Overview** — product promise, live workspace status from `/api/health`, the three-step workflow, the seven routing teams, and operating principles. No metrics are invented.
- **Route a request** — the primary task. Intake form on the left, result and dispatch guidance on the right. The result distinguishes a suggestion, a review cue, matched signals, competing topics, and the decision margin.
- **Routing insights** — the explanation vocabulary, the two review conditions, how to read a result, and an explicit evidence boundary. Operational statistics are intentionally absent from the public demo.
- **Model health** — live availability from `/api/health`, a single synthetic `/api/predict` probe, and the endpoints in use. No uptime percentage, request volume, or accuracy figure is fabricated.
- **Documentation** — API contract, local workflow, deployment commands, data handling, and known limitations.

The navigation contains only destinations that exist. There are no placeholder pages.

## Design tokens

Tokens live in `:root` in `styles.css`. Components use tokens only; hex values appear only in the token block (plus a few fixed illustration and callout surfaces).

### Colour

| Token | Value | Use |
|---|---|---|
| `--bg` | `#f6f3eb` | Page background |
| `--bg-deep` | `#f1ece1` | Sidebar |
| `--surface` | `#fffdf8` | Panels and controls |
| `--surface-2` | `#fbf8f1` | Quiet inset surfaces |
| `--surface-sunken` | `#f3eee4` | Notes, chips, skeleton bases |
| `--ink` | `#1b211e` | Primary text |
| `--ink-soft` | `#38423e` | Body and secondary headings |
| `--muted` | `#5f6862` | Supporting text |
| `--faint` | `#626a64` | Labels and metadata |
| `--line` | `#e3ddcf` | Hairline borders |
| `--line-strong` | `#cfc6b4` | Control outlines |
| `--petrol` | `#1d5a54` | Primary action, active navigation, links |
| `--petrol-deep` | `#143f3b` | Hover, team name emphasis |
| `--petrol-soft` | `#e6efeb` | Active nav, icon tiles |
| `--green` / `--green-soft` | `#2b6a4c` / `#e8f1ea` | No review cue / operational |
| `--amber` / `--amber-soft` | `#8a5a14` / `#f8eeda` | Review recommended / model warning |
| `--red` / `--red-soft` | `#9e3a31` / `#f7e9e6` | Errors |

Every text/background pairing used in shipped views was checked with axe-core; all five views pass at desktop and mobile widths with zero violations.

### Type

- Display: `"Iowan Old Style", "Palatino Linotype", "Book Antiqua", Georgia, serif` — page headings and the brand wordmark.
- UI/body: `"Inter", "Avenir Next", "Segoe UI", system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif` — all controls, labels, body copy, and data.
- Mono: `"SF Mono", "JetBrains Mono", Menlo, Consolas, monospace` — code, counters, and margin values.
- Page heading: `clamp(30px, 3.2vw, 40px)`; overview statement: `clamp(36px, 4.6vw, 56px)`.
- Body: 15px / 1.55; panel body 12.5–13px; metadata 9–11.5px, uppercase labels tracked at `.15em`.
- Numbers use tabular figures where they are compared or refreshed.

### Spacing, shape, depth

- Spacing follows a 4px base: 4, 6, 8, 10, 12, 14, 16, 18, 20, 24, 28, 32, 36, 44.
- Radii: 6px chips/inputs small, 8px buttons, 10px medium controls, 14px panels, 18px reserved.
- Shadows: one 1px ambient shadow and one very soft raised shadow. Borders do most of the separation work.
- Layout: 272px sidebar, 64px top bar, content capped at 1320px, 40px desktop gutters.

### Motion

- `--motion-fast: 120ms`, `--motion-base: 180ms`, `--motion-slow: 280ms`.
- One ease-out curve for entrances; one ease-in curve available for exits.
- View change: 5px rise + fade. Result: 4px rise + fade. Skeleton and status dots pulse gently.
- `prefers-reduced-motion: reduce` removes movement and leaves static states. No autoplaying or looping decorative motion.

## Component behaviour

- **Navigation** uses `aria-current="page"`, hash routes, and moves focus to the new page heading. The mobile drawer sets `inert` on the main region while open, closes on Escape or scrim click, and returns focus to the menu button.
- **Intake form** uses native selects and textarea with no assumed product or coverage value, explicit labels, required notes, helper text, a live character counter, and inline errors tied through `aria-describedby`. Validation runs in DOM order and moves focus to the first invalid field; errors clear as each field is corrected. Loading disables the button and prevents duplicate submissions; form values survive every error.
- **Result panel** states: empty, working skeleton, review, clear, and error. Request text never enters `innerHTML`. The decision margin is labelled as a ranking gap and is never presented as a probability. Below 980px a completed result scrolls into view beneath the sticky bar and its heading takes focus, so the answer is not left below the fold.
- **Health** distinguishes API reachability from model availability, because `/api/health` reports `model_loaded` locally and `model_present` on Vercel. The synthetic probe is a fixed, non-customer example and reports the observed HTTP status and client round-trip time. Opening the route view also sends that fixed example once as a silent warm-up, so a serverless cold start is paid before the operator's real submission.
- **Copy summary** copies a plain-text routing note; clipboard failure is announced rather than silently ignored.

## Responsive behaviour

Breakpoints: 1240, 1120, 980, 820, 640, 520, 400px.

- 1440/1280: sidebar rail, two-column overview, form beside result.
- 1024: sidebar rail, form and result stack; result and guidance sit side by side.
- 980: rail becomes an off-canvas drawer; the top bar exposes the menu control.
- 768: all major grids stack; form keeps two columns.
- 640: form fields, tables, and actions stack; tables become labelled records; code wraps.
- 390/320: gutters reduce to 16/12px, headings step down, the user block hides, and every control remains at least 44px tall.

No viewport produces horizontal page overflow. Wide tables are either reflowed into records or kept inside a focusable scroll region.

## Accessibility

Target: WCAG 2.2 AA.

- Semantic landmarks (`nav`, `main`, `header`, `footer`), one `h1` per view, ordered headings.
- Skip link to `#main`; visible 2px petrol focus ring on every interactive element.
- Form labels, help text, error text, `aria-invalid`, and focus transfer on validation failure.
- Result updates announced through a polite live region; the result panel exposes `aria-busy` while working.
- Mobile drawer: `aria-expanded`, `aria-controls`, Escape to close, `inert` background, focus returned to the trigger.
- Status is never conveyed by colour alone: labels, icons, and text accompany green/amber/red.
- Contrast checked with axe-core; zero violations on all five views at 1440px and 390px.
- Motion honours reduced-motion; layout reflows at 320px and 400% zoom without clipping.

## Alternatives considered

- **Midnight console** — dark-first infrastructure aesthetic with compact mono data. Rejected because the primary user is a service-desk employee reading customer prose, and the task explicitly asked for a light-first enterprise workspace.
- **Birch storefront** — warmer retail-friendly surfaces with softer, larger cards. Rejected because it would make an internal routing decision feel like a consumer purchase and would weaken the operations hierarchy.

## Constraints preserved

The frontend remains plain HTML, CSS, and JavaScript served alongside the existing Python serverless functions. The same-origin `POST /api/predict` and `GET /api/health` contracts are unchanged, the model is still loaded server-side from `model.joblib`, and no external AI service, API key, or browser-side inference was added. The Content Security Policy in `vercel.json` is unchanged; all icons are inline SVG and no external font or script is requested.
