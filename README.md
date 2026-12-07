# Kestrel Home service-request router

Local, no-API-key routing prototype built from the supplied Task 1 V2 pack. The prediction target is the historical `team_label` (the vendor bot's initial queue). This prototype meets the requested historical label-match bar, but it has **not** established that it reduces real misroutes. See [the memo](memo-to-ritu.md) and [evaluation evidence](evidence/evaluation.md) before any operational decision.

**Live demo:** <https://kestrel-service-router.vercel.app>

## Requirements

- Python 3.9 or newer
- The supplied input pack in this folder (filenames may keep their downloaded ID prefix)
- No paid API key or network access at runtime

Install locally and build the model and predictions:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python train_model.py
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` instead. The training step reads the local `*-train.csv`, `*-test_unlabelled.csv`, `*-resolution_log.csv`, and `*-sample_submission.csv` files. It writes `model.joblib`, `predictions.csv`, and evaluation files under `evidence/`. It does not alter the supplied data.

## Start the local service

```sh
. .venv/bin/activate
python app.py
```

Open <http://127.0.0.1:8000>. The server binds to loopback by default. The responsive service desk screen submits one record to `POST /api/predict` and displays the suggested team and an employee-readable explanation. It checks `GET /api/health` and reports model availability; if `model.joblib` is missing, the screen still opens and the API politely returns HTTP 503 with the training command. No paid API or model API is used. The screen's Pewter design direction and API contract are documented in `docs/design.md` and `docs/api-contract.md`.

Example request:

```sh
curl -s http://127.0.0.1:8000/api/predict \
  -H 'Content-Type: application/json' \
  -d '{"request_text":"Water purifier showing error code E3","channel":"chat","product_family":"Water Purifier","warranty_status":"in_warranty"}'
```

The response includes `team`, `reasons`, `review_recommended`, and a `decision_margin`. A margin is only a ranking cue, not a probability. Do not send customer personal information to the demo; the request logs omit message bodies, but the service is not a production privacy or access-control system.

## Deploy to Vercel

The project includes Vercel Python Functions for `/api/predict` and `/api/health`. From the project root, run `vercel link`, then `vercel deploy` for a preview and `vercel deploy --prod` for production. The frontend calls the same-origin function. `vercel.json` sets the page's content security policy and baseline security headers. `.vercelignore` excludes the original input pack, predictions, memo, and detailed evaluation from the deployment bundle; the trained model is included so predictions work. The Vercel URL is public unless the project is configured for production access protection.

## Validate and test

```sh
. .venv/bin/activate
python -m unittest discover -s tests -v
```

`evidence/evaluation.md` records sample sizes, accuracy with Wilson intervals, macro F1, balanced accuracy, confusion analysis, the review cue, candidate comparison, data exclusions, and failure cases. The temporal holdout is the primary estimate because it resembles the later all-CRM test period. The score estimates historical label agreement, not dispatch correctness.

## Publication and data handling

The supplied operations policy says customer and operational data must not be published or shared beyond the engagement team. The account owner explicitly requested a public GitHub repository and Vercel deployment despite that restriction. The public repository includes `predictions.csv` and `model.joblib`, both derived from the supplied operational records; this is a policy conflict. Raw input files are excluded from Git and the Vercel deployment bundle. No public Drive upload is part of this project.

The local `model.joblib` is a trusted pickle-based artifact; load only the artifact produced by this project's `train_model.py`.
