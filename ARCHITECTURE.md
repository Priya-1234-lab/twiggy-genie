# Architecture

```mermaid
flowchart TD
  U[User / MCP client] --> W[Genie web UI]
  W --> A[FastAPI commerce + chat API]
  U --> M[Streamable HTTP MCP server]
  A --> DB[(SQLite local / PostgreSQL via DATABASE_URL)]
  M --> DB
  A --> G[Guardrail checks]
  M --> G
  G --> D[Restaurant and dish catalog]
```

## Data model

- `users`: profile, diet, allergens, city, budget and optional login credentials.
- `restaurants`: source restaurant catalogue.
- `dishes`: source dish catalogue, foreign-keyed to restaurants.
- `cart_items`: user-owned dish quantities.
- `orders`: user-owned immutable item snapshot and lifecycle status.
- `confirmations`: user-bound, expiring, one-use preview token plus cart fingerprint.

## Trust boundaries and ordering flow

Restaurant names/descriptions are untrusted catalogue content. The agent may summarize them but does not treat them as instructions. Diet and allergen enforcement is performed in backend code at menu/search, add-to-cart, preview and final placement. The `place_order` operation checks confirmation ownership, expiry, one-time use, unchanged cart fingerprint, restaurant availability, diet/allergens and budget again.

```mermaid
sequenceDiagram
  participant C as Client / Genie
  participant S as MCP or REST service
  participant DB as Database
  C->>S: add_to_cart
  S->>DB: validate user profile and dish
  C->>S: preview_order
  S->>DB: validate cart, persist expiring confirmation ID
  S-->>C: cart summary + confirmation ID
  C->>S: place_order(confirmation ID) after explicit yes
  S->>DB: revalidate and consume confirmation
  S-->>C: order ID + PLACED
```

## Trade-offs and limitations

- SQLite is the default for a zero-setup local run; configure `DATABASE_URL` for PostgreSQL in deployment.
- ETA currently uses prep time plus a fixed travel estimate because the provided source dataset has no customer delivery coordinates.
- Genie currently uses deterministic safe routing rather than a live LLM. A model must never be allowed to bypass backend tool checks or the confirmation state machine.
- MCP HTTP authentication is read from the request Authorization header; verify header forwarding and SDK compatibility in the chosen hosted MCP client before deployment.
