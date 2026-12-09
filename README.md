# Kestrel Home — service intelligence

A local, no-API-key service-request router for Kestrel Home. An employee captures a request, the bundled scikit-learn model suggests a service team, and the workspace explains the signals, flags requests that need review, and leaves the dispatch decision with a person.

**Live demo:** <https://kestrel-service-router.vercel.app>

![Kestrel Home overview](docs/screenshots/desktop-overview.png)

<p align="center">
  <img src="docs/screenshots/mobile-overview.png" alt="Kestrel Home overview on mobile" width="320">
  <img src="docs/screenshots/mobile-routing-result.png" alt="Routing suggestion on mobile" width="320">
</p>

## What the workspace includes

- **Overview** — workspace status from the live health endpoint, the routing workflow, the seven supported teams, and the operating principles.
- **Route a request** — intake for channel, product family, warranty status, and issue text; neutral defaults, inline validation on every field, and a suggestion panel with the rationale, matched signals, competing topics, review cue, and decision margin.
- **Routing insights** — the explanation vocabulary, the two review conditions, how to read a result, and an explicit evidence boundary.
- **Model health** — live API/model availability, a single synthetic prediction probe with observed round-trip time, and the endpoints in use.
- **Documentation** — the API contract, local workflow, deployment commands, data handling, and limitations.

No customer records, request volumes, uptime percentages, or accuracy figures are displayed. The result is always presented as a suggestion that needs employee review.

## Technology stack

- **Frontend:** semantic HTML, hand-written CSS design tokens, vanilla JavaScript. Hash-based views, no framework, no build step, no external fonts or icon packages. Icons are inline SVG.
- **Backend:** Python 3.9+, scikit-learn, joblib. The model is loaded server-side from `model.joblib`; inference is local.
- **Serving:** `app.py` for local use and Vercel Python Functions (`api/predict.py`, `api/health.py`) in deployment. Both use the same `routing.py` logic.
- **Design verification:** Playwright browser checks and axe-core accessibility scans.

The existing `POST /api/predict` and `GET /api/health` contracts are unchanged. See [docs/api-contract.md](docs/api-contract.md).

## Requirements

- Python 3.9 or newer
- The supplied input pack in this folder (filenames may keep their downloaded ID prefix)
- No paid API key and no network access at runtime

## Quick start

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python train_model.py
python app.py
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` instead.

Open <http://127.0.0.1:8000>. The server binds to loopback by default. `python train_model.py` reads the supplied `*-train.csv`, `*-test_unlabelled.csv`, `*-resolution_log.csv`, and `*-sample_submission.csv` files, then writes `model.joblib`, `predictions.csv`, and evaluation files under `evidence/`. It does not modify the supplied data.

If `model.joblib` is missing, the screen still loads, `/api/health` reports the model as unavailable, and `/api/predict` returns HTTP 503 with a setup hint. The synthetic health probe will show the same failure.

## API

```sh
curl -s http://127.0.0.1:8000/api/predict \
  -H 'Content-Type: application/json' \
  -d '{"channel":"chat","product_family":"Water Purifier","warranty_status":"in_warranty","request_text":"Water purifier showing error code E3"}'
```

The response contains `team`, `reasons`, `review_recommended`, `confidence_note`, and `decision_margin`. A margin is a ranking gap between the top two scores, not a calibrated probability. The full request/response shape and error table are in [docs/api-contract.md](docs/api-contract.md).

## Screens

| Desktop | Model health |
| --- | --- |
| ![Routing result](docs/screenshots/desktop-routing-result.png) | ![Model health](docs/screenshots/desktop-model-health.png) |

The UI adapts at 1440, 1280, 1024, 768, 390, and 320 px. The sidebar becomes an off-canvas drawer below 980 px; the result and guidance stack; wide tables reflow into labelled records.

## Testing

Run the Python suite:

```sh
. .venv/bin/activate
python -m unittest discover -s tests -v
```

The suite covers team normalisation, explanation safety, review cues, the JSON endpoint, malformed input, the missing-model response, and asset serving. The current run passes 10 tests.

Browser verification performed during the redesign:

- Render, navigation, and document titles for all five views at 1440×900 and 390×844.
- Successful prediction against the bundled model, plus the empty, loading, 400, 500, 503, health-warning, and health-unreachable states.
- Form values preserved on failure; duplicate submissions blocked; focus moved to the first invalid field.
- Validation order across the three selects and the issue text, with errors cleared as each field is corrected.
- Mobile drawer open/close via button, scrim, Escape, and link navigation; `inert` background while open.
- After a mobile submission, the result panel scrolls into view and its heading takes focus; the selected route view warms the endpoint so a serverless cold start does not meet the first real submit.
- Clipboard copy verified with browser clipboard permission; the fallback is announced when permission is denied.
- No horizontal overflow at 1440, 1280, 1024, 768, 390, or 320 px.
- No unexpected console or network errors (the intentional 500 test is the only logged failure).
- axe-core scan of all five views at desktop and mobile: **0 violations**. Keyboard walk: every focused control had a visible outline.

[design.md](docs/design.md) documents the full token system, responsive rules, and accessibility decisions.

## Deploy to Vercel

The project includes Vercel Python Functions and is already linked to the `kestrel-service-router` project.

```sh
vercel link
vercel deploy          # preview
vercel deploy --prod   # production
```

`vercel.json` includes `model.joblib` in the serverless bundle, allows up to 60 seconds for a cold inference, and keeps the existing security headers and CSP. `.vercelignore` excludes the original input pack, evaluation material, and local work files. Deployment protection is disabled so preview and production deployment URLs open without a Vercel login — treat every deployment URL as public. The deployment is a demo without authentication or rate limiting.

After deployment, verify:

```sh
curl -s https://<deployment>/api/health
curl -s https://<deployment>/api/predict \
  -H 'Content-Type: application/json' \
  -d '{"channel":"chat","product_family":"Water Purifier","warranty_status":"in_warranty","request_text":"Water purifier showing error code E3"}'
```

## Data handling and publication

The supplied operations policy says customer and operational data must not be published or shared beyond the engagement team. The account owner explicitly requested a public GitHub repository and Vercel deployment despite that restriction. Raw input files are excluded from Git and from the Vercel bundle. `predictions.csv` and `model.joblib`, which are derived from supplied operational records, remain in the repository as required submission artifacts.

The workspace asks operators not to enter personal information, does not log request bodies, and does not persist requests. The public UI deliberately shows no customer records, request volumes, uptime, or live accuracy.

## Known limitations

- The router suggests a queue; it does not dispatch, contact a customer, or create a ticket.
- The decision margin is a ranking signal, not a calibrated confidence score or error probability.
- Evaluation measures historical label agreement, not real-world misroute reduction. See [the memo](memo-to-ritu.md) and the internal evaluation notes.
- The demo has no authentication, access control, rate limiting, or production privacy guarantees.
- The first inference after an idle period can still hit a serverless cold start. The route view sends one fixed, non-customer warm-up request while the operator fills the form, and the client waits up to 60 seconds; warm predictions complete in under a second.
- `model.joblib` is a trusted pickle artifact. Load only the bundle produced by this project's `train_model.py`.

Submission artifacts (`predictions.csv`, `model.joblib`) remain in the repository root. Design decisions are in [docs/design.md](docs/design.md); the API contract is in [docs/api-contract.md](docs/api-contract.md).
