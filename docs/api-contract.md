# Routing API contract

The workspace calls the same-origin Python endpoints. No browser-side model, API key, or external AI service is used.

## `POST /api/predict`

- **Authentication:** none in this assessment demo.
- **Request content type:** `application/json` (UTF-8).
- **Maximum body:** 64 KB at the server boundary.
- **Request fields:**

| Field | Type | Allowed values |
|---|---|---|
| `channel` | string | `chat`, `whatsapp`, `ivr`, `email`, or `unknown` |
| `product_family` | string | `Water Purifier`, `Air Fryer`, `Mixer Grinder`, `Induction Cooktop`, `Room Heater`, `Ceiling Fan`, `Robot Vacuum`, or `unknown` |
| `warranty_status` | string | `in_warranty`, `shield`, `out_of_warranty`, `unknown` |
| `request_text` | string | Free text up to the server body limit; the interface caps input at 2,000 characters |

At least one meaningful field is required. The server rejects a record that has no request text and no known categorical details.

- **Success (`200`):**

```json
{
  "team": "Repairs",
  "reasons": {
    "summary": "Request mentions “error code”; Repairs handles product faults, breakdowns, error codes, noise, leaks, and technician fixes.",
    "matched_signals": ["error code"],
    "competing_topics": {},
    "team_scope": "product faults, breakdowns, error codes, noise, leaks, and technician fixes"
  },
  "review_recommended": true,
  "confidence_note": "Decision margin is a ranking signal, not a calibrated probability.",
  "decision_margin": 0.6966
}
```

`reasons.competing_topics` maps other signal families to the phrases found in the submitted text. It is empty when no competing family is present. `decision_margin` is the difference between the top two ranking scores; it is not a probability.

- **Errors:** the response body is `{ "error": string }` with `Content-Type: application/json`.

| Status | Meaning |
|---|---|
| `400` | Invalid JSON, invalid request length, or a record with no usable fields. |
| `413` | Body exceeds the 64 KB limit. |
| `503` | The model artifact is not loaded or not included in the deployment. |
| `500` | Inference failed. The message is intentionally generic and exposes no paths or stack traces. |

- **Client handling:** the button is disabled while a request is pending, duplicate submissions are blocked, and form values are never cleared on failure. The result panel shows the server message plus a status-specific next step (`400` check details, `413` shorten text, `503` open Model health, `500` retry). Network and timeout failures are distinguished from HTTP errors. The result is announced through a polite live region.

## `GET /api/health`

- **Success (`200`):** JSON with `status: "ok"` and a model availability flag.
  - Local server: `{ "status": "ok", "model_loaded": true }`
  - Vercel function: `{ "status": "ok", "model_present": true }`
- **Client handling:** the workspace treats either `model_loaded` or `model_present` as the availability signal. A reachable API with a missing model is shown as "Model unavailable", distinct from an unreachable API. The response is fetched with `cache: "no-store"`.

## Privacy and logging

- The interface asks operators not to enter names, phone numbers, addresses, or account identifiers.
- Request bodies are not written to service logs; only request metadata is logged.
- This demo does not persist requests, collect analytics, or expose request volume, uptime, or accuracy figures.
- The service is an assessment prototype without authentication, rate limiting, or production access control.
