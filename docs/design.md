# Kestrel Home service desk design direction

## Chosen direction

- **Theme:** Pewter, light-first. A calm blue-grey operations palette keeps the customer issue and routing result easy to scan; petrol is reserved for the main action and routing emphasis, with plum used only for review guidance.
- **Screen archetype:** Utility intake. The job is to route one request at a time, so the page opens directly on the form and its result instead of a marketing hero.
- **Navigation:** Minimal left rail with one active destination. It anchors the workspace and makes the current intake screen clear without implying unfinished workflows are available.
- **Rhythm:** Two columns on wide screens: request details on the left and recommendation plus dispatch guidance on the right; it stacks on smaller screens.
- **Panels:** Edged, flat surfaces. Clear borders create separation for operational content without decorative shadows.
- **Buttons:** Compact, squared controls match the precise operations setting; the primary action is visually distinct.
- **Type voice:** Crisp sans-serif headings and neutral body text. System fallbacks keep the page usable offline; tabular numerals aid the character counter.
- **Imagery:** No decorative imagery. A small route-node illustration explains the result area while empty.
- **Motion:** Minimal. Short focus and button transitions only, disabled under reduced-motion preference.
- **Density:** Airy. The request form is a short intake, so spacing supports quick scanning and avoids a cramped CRM look.

## Alternatives

- Birch: warmer storefront-style neutrals, soft panels, and a friendly all-sans voice.
- Midnight: dark-first, technical console with compact spacing and teal highlights.

## Existing app constraints

The project is a plain HTML/CSS/JavaScript frontend deployed with Vercel Python functions. The existing same-origin `POST /api/predict` contract is preserved. No framework or third-party frontend dependency was added.
