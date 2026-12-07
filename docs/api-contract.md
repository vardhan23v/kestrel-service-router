# Routing API contract

The screen calls the existing same-origin endpoint. No browser-side model or API key is used.

## `POST /api/predict`

- **Authentication:** none in this assessment demo.
- **Request:** JSON object with `request_text` (string, up to 64 KB at the server boundary), `channel`, `product_family`, and `warranty_status` (strings).
- **Success (`200`):** `{ "team": string, "reasons": { "summary": string, ... }, "review_recommended": boolean, "confidence_note": string, ... }`.
- **Client handling:** disable duplicate submissions while pending; show the suggestion and review cue on success; preserve form values and show a retry instruction for failed requests.
- **Errors:** `400` invalid JSON or field values; `413` body exceeds the server limit; `503` model unavailable; `500` prediction failure. Error response: `{ "error": string }`.
- **Privacy:** the UI tells operators not to enter personal information. The service does not log message bodies.
