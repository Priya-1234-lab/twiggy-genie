# Twiggy Genie — AI-first food ordering over MCP

A working starter implementation for the AccioJob AI Engineer brief. It includes the supplied dataset (120 restaurants, 3,000 dishes, 40 intents), a FastAPI commerce API, per-user JWT auth, a separate Streamable HTTP MCP server, a browser Genie interface, code-enforced diet/allergen checks, one-use order preview confirmations, an order lifecycle simulator, and an evaluation smoke runner.

## Important implementation status

- Commerce API, evaluation token contract, user isolation, menu/cart/order endpoints: implemented.
- MCP tools: implemented with the official Python MCP SDK in `app/mcp_server.py`; run separately and verify against MCP Inspector before public submission.
- Genie UI: working browser UI with deterministic intent routing and explicit cart preview/confirmation. It is **not yet a production LLM agent**; `GROQ_API_KEY` is reserved for a future model integration. Do not describe it as Groq-powered until integrated and tested.
- ETA: prep time + a fixed 12-minute travel estimate (the source data does not include a user's delivery coordinates).
- Evals: `evals/run_evals.py` executes 25 supplied intents as smoke tests. Its success metric means the API returned a response, not that every expected outcome was satisfied. Review and improve before claiming benchmark success.

## Run locally

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Windows: copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000. Create a demo profile in the page. For the required automated token contract:

```bash
curl -X POST http://127.0.0.1:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

The response contains a bearer token usable with REST and MCP tools.

## Run MCP server

In a second terminal, activate the same virtual environment and run:

```bash
python -m app.mcp_server
```

The Streamable HTTP MCP endpoint is `http://127.0.0.1:8001/mcp`. Configure the MCP client to send `Authorization: Bearer <token>` on its HTTP request. Tools exposed: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.

## Tests and evals

```bash
pytest -q
python evals/run_evals.py
```

The eval runner writes `evals/results.json`. It intentionally labels the current run as smoke-level; manually validate the expected outcomes and hidden-test-style adversarial cases before publishing any performance claim.

## API overview

- `POST /api/auth/signup`, `POST /api/auth/login`
- `POST /api/eval/token` (required test contract)
- `GET/PUT /api/profile`
- `GET /api/restaurants`, `GET /api/restaurants/{id}/menu`, `GET /api/dishes`
- `POST/GET/DELETE /api/cart`, `POST /api/cart/items`, `DELETE /api/cart/items/{dish_id}`
- `POST /api/orders/preview`, `POST /api/orders/place?confirmation_id=...`
- `GET /api/orders`, `GET /api/orders/{id}`, `POST /api/orders/{id}/advance`, `POST /api/orders/{id}/cancel`
- `POST /api/genie/chat`

## Security notes

Never commit `.env`, API keys, real user credentials or production database credentials. Change `SECRET_KEY` before deployment. The evaluation token endpoint intentionally creates fresh test users without passwords. Restaurant descriptions are treated as untrusted display data and are never executed as instructions. Cart and order records are scoped by authenticated user ID. Confirmation IDs are one-use, user-bound, expire after ten minutes, and are invalidated if the cart changes.
