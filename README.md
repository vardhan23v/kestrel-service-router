# Kestrel Home service-request router

Local, no-API-key routing prototype built from the supplied Task 1 V2 pack. The prediction target is the historical `team_label` (the vendor bot's initial queue). This prototype meets the requested historical label-match bar, but it has **not** established that it reduces real misroutes. See [the memo](memo-to-ritu.md) and [evaluation evidence](evidence/evaluation.md) before any operational decision.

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

Open <http://127.0.0.1:8000>. The server binds to loopback by default. The browser screen submits one record to `POST /api/predict` and displays the suggested team and an employee-readable explanation. `GET /api/health` reports whether a model was loaded. If `model.joblib` is missing, the screen still opens and the API politely returns HTTP 503 with the training command. No model API is used.

Example request:

```sh
curl -s http://127.0.0.1:8000/api/predict \
  -H 'Content-Type: application/json' \
  -d '{"request_text":"Water purifier showing error code E3","channel":"chat","product_family":"Water Purifier","warranty_status":"in_warranty"}'
```

The response includes `team`, `reasons`, `review_recommended`, and a `decision_margin`. A margin is only a ranking cue, not a probability. Do not send customer personal information to the demo; the request logs omit message bodies, but the service is not a production privacy or access-control system.

## Validate and test

```sh
. .venv/bin/activate
python -m unittest discover -s tests -v
```

`evidence/evaluation.md` records sample sizes, accuracy with Wilson intervals, macro F1, balanced accuracy, confusion analysis, the review cue, candidate comparison, data exclusions, and failure cases. The temporal holdout is the primary estimate because it resembles the later all-CRM test period. The score estimates historical label agreement, not dispatch correctness.

## Data handling

The supplied operations policy says customer and operational data must not be published or shared beyond the engagement team. Keep this folder private. Do not push the supplied data, model artifact, predictions, or evidence to a public repository or public Drive. If an approved engagement-team handoff is required, share only through an approved private channel. This project folder did not contain Git metadata, so no Git repository or public link was created.

The local `model.joblib` is a trusted pickle-based artifact; load only the artifact produced by this project's `train_model.py`.
