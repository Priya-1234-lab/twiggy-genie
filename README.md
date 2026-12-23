# 🍔 Twiggy Genie – Food Ordering Assistant over MCP

**Order food by chatting with Genie.**

Twiggy Genie is a food-ordering application that allows users to discover restaurants, explore menus, manage carts, preview orders, place orders, and track deliveries through a browser-based Genie interface and a remote Model Context Protocol (MCP) server.

The project is built using Python, FastAPI, PostgreSQL, HTML, CSS, JavaScript, and the official Python MCP SDK.

---

## 🚀 Live Deployment

| Component | URL |
|---|---|
| Live Frontend | https://twiggy-genie-frontend.onrender.com/ |
| Backend API | https://twiggy-genie-api-sg.onrender.com |
| API Documentation | https://twiggy-genie-api-sg.onrender.com/docs |
| Remote MCP Endpoint | https://twiggy-genie-mcp-cd0d.onrender.com/mcp |
| GitHub Repository | https://github.com/Priya-1234-lab/twiggy-genie |

**Deployment status:** Frontend, backend API, PostgreSQL database, and remote MCP service deployed on Render.

Note: Render free services may spin down after inactivity, causing delays during the first request.

---

## 🎥 Project Demo & Walkthrough

**Watch the complete Twiggy Genie project demonstration:**

[▶ Watch Twiggy Genie – Screen Recording](https://drive.google.com/file/d/1V0SWx1PVlaNffEd8rFTSkpLvHU55vmXx/view?usp=sharing)

The walkthrough covers:

- Live application demonstration.
- Restaurant search and dietary filtering.
- Adding dishes to the cart.
- Order preview, placement, and tracking.
- FastAPI backend documentation.
- Remote MCP server and all eight MCP tools.
- GitHub source code and project architecture.

---

## ✨ Features

### 1. Restaurant Discovery

- Search restaurants by city and cuisine.
- Filter vegetarian restaurants and dishes.
- Filter by price, rating, and estimated delivery time.
- Browse restaurant menus.

### 2. Genie Chat Interface

- Interact with Genie using natural-language-style requests.
- Explore food options based on budget and preferences.
- Request vegetarian and spicy food options.
- Discover restaurants and menu items.

The current Genie interface uses deterministic intent routing. A production LLM integration is not enabled yet.

### 3. Cart Management

- Add dishes to the cart.
- Update item quantities.
- View cart items and total price.
- Enforce user budget restrictions.

### 4. Order Management

- Preview orders before confirmation.
- Generate one-use order confirmation IDs.
- Place orders after explicit confirmation.
- Track order status.
- Cancel eligible orders.

### 5. User Authentication

- User registration and login.
- JWT-based authentication.
- User-specific profiles and carts.
- User-specific order access.

### 6. Safety and Guardrails

- Dietary preference filtering.
- Allergen compatibility checks.
- Budget enforcement.
- ₹2,000 hard order approval threshold.
- User-specific cart and order isolation.
- One-use confirmation IDs.
- Confirmation expiration after 10 minutes.
- Restaurant descriptions are treated as untrusted display data.

---

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Database | PostgreSQL / SQLite |
| ORM | SQLAlchemy |
| Authentication | JWT |
| MCP | Official Python MCP SDK |
| API Server | Uvicorn |
| Testing | Pytest |
| Deployment | Render |
| Version Control | Git and GitHub |

---

## 🏗️ Project Architecture

The application contains three main components:

**1. Frontend**

- Browser-based Genie interface.
- Login and guest access.
- Restaurant discovery and cart management.
- Order preview and confirmation.

**2. Commerce API**

- Handles authentication and user profiles.
- Manages restaurants, dishes, carts, and orders.
- Enforces dietary, allergen, and budget constraints.
- Uses PostgreSQL in deployment and SQLite by default locally.

**3. MCP Server**

- Exposes food-ordering functionality through Streamable HTTP.
- Authenticates requests using bearer tokens.
- Provides eight tools for restaurant discovery and order management.

### Architecture Flow

```text
Browser Frontend
       |
       v
FastAPI Commerce Backend
       |
       v
PostgreSQL Database


MCP Client
       |
       v
Remote MCP Server
       |
       v
Commerce Services
       |
       v
PostgreSQL Database
```

---

## 🔌 MCP Tools

The remote MCP server exposes the following eight tools:

| Tool | Description |
|---|---|
| `search_restaurants` | Search restaurants using city, cuisine, price, and preferences. |
| `get_menu` | Retrieve dishes compatible with the user's dietary and allergen profile. |
| `add_to_cart` | Add dishes to the cart with budget validation. |
| `view_cart` | Display the current user's cart. |
| `preview_order` | Validate the cart and generate a confirmation ID. |
| `place_order` | Place an order using a valid confirmation ID. |
| `track_order` | Retrieve order status and delivery information. |
| `cancel_order` | Cancel eligible orders. |

### MCP Endpoint

Remote Streamable HTTP endpoint:

```text
https://twiggy-genie-mcp-cd0d.onrender.com/mcp
```

Authentication:

```text
Authorization: Bearer <YOUR_ACCESS_TOKEN>
```

### MCP Verification

The remote MCP server was tested using MCP Inspector.

All eight tools were successfully discovered through the deployed MCP endpoint.

---

## 📂 Project Structure

```text
twiggy-genie/
│
├── app/
│   ├── main.py
│   ├── mcp_server.py
│   └── ...
│
├── data/
│   └── sample datasets
│
├── evals/
│   └── run_evals.py
│
├── frontend/
│   └── index.html
│
├── tests/
│   └── ...
│
├── .env.example
├── .gitignore
├── ARCHITECTURE.md
├── Dockerfile
├── README.md
└── requirements.txt
```

---

## 💻 Run Locally

### Prerequisites

- Python 3.11 or later
- Git
- pip
- Virtual environment

### Step 1: Clone the Repository

```bash
git clone https://github.com/Priya-1234-lab/twiggy-genie.git

cd twiggy-genie
```

### Step 2: Create a Virtual Environment

Windows PowerShell:

```powershell
python -m venv .venv

.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python -m venv .venv

source .venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Windows PowerShell:

```powershell
copy .env.example .env
```

Open `.env` and configure the required environment variables.

Use a secure, randomly generated `SECRET_KEY`. Configure `DATABASE_URL` if using PostgreSQL. Never commit real secrets or database credentials.

### Step 5: Start the Backend API

```bash
uvicorn app.main:app --reload --port 8000
```

API URL:

```text
http://127.0.0.1:8000
```

Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

### Step 6: Start the MCP Server

Open a second terminal, activate the same virtual environment, and run:

```bash
python -m app.mcp_server
```

Local MCP endpoint:

```text
http://127.0.0.1:8001/mcp
```

### Step 7: Open the Frontend

Open `frontend/index.html` in your browser, or use the deployed frontend:

https://twiggy-genie-frontend.onrender.com/

---

## 🔐 Authentication

The application supports JWT bearer-token authentication.

For the evaluation token contract, use:

**Endpoint:**

```http
POST /api/eval/token
```

**Example request:**

```json
{
  "diet": "veg",
  "allergens": [],
  "city": "Bengaluru",
  "budget": 500
}
```

The response contains an access token that can be used to authenticate API and MCP requests.

Do not publish real access tokens.

---

## 📡 API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/signup` | Register a user |
| POST | `/api/auth/login` | Authenticate a user |
| POST | `/api/eval/token` | Generate evaluation token |
| GET | `/api/profile` | Retrieve user profile |
| PUT | `/api/profile` | Update user profile |
| GET | `/api/restaurants` | List restaurants |
| GET | `/api/restaurants/{id}/menu` | Retrieve restaurant menu |
| GET | `/api/dishes` | Search dishes |
| GET | `/api/cart` | View cart |
| POST | `/api/cart` | Create or manage cart |
| POST | `/api/cart/items` | Add cart items |
| DELETE | `/api/cart/items/{dish_id}` | Remove cart item |
| POST | `/api/orders/preview` | Preview an order |
| POST | `/api/orders/place` | Place an order |
| GET | `/api/orders` | List user orders |
| GET | `/api/orders/{id}` | Track an order |
| POST | `/api/orders/{id}/advance` | Advance simulated order status |
| POST | `/api/orders/{id}/cancel` | Cancel an eligible order |
| POST | `/api/genie/chat` | Genie chat endpoint |

Refer to the Swagger documentation for request and response schemas.

---

## 🧪 Testing

Run the test suite:

```bash
pytest -q
```

Run the evaluation script:

```bash
python evals/run_evals.py
```

The evaluation runner executes 25 supplied intent scenarios as smoke tests.

**Important:** The current evaluation is smoke-level. A successful API response does not necessarily establish that every expected intent outcome or constraint was satisfied. Manual semantic validation is still required before claiming benchmark-grade accuracy.

---

## 📦 Dataset

The project includes the supplied sample food-commerce dataset:

- 120 restaurants
- 3,000 dishes
- 40 sample intents

The dataset supports restaurant discovery, menu browsing, filtering, and evaluation scenarios.

---

## 📍 ETA Calculation

The current delivery estimate is calculated using:

```text
Estimated ETA = Preparation Time + 12 Minutes
```

The 12-minute travel estimate is fixed. Real-time maps, geospatial routing, and live delivery tracking are not integrated.

---

## 🔒 Security Considerations

- Never commit `.env` files or production credentials.
- Use secure JWT signing keys.
- Authenticate protected API and MCP requests.
- Scope carts and orders to authenticated users.
- Validate dietary and allergen restrictions.
- Enforce budget constraints.
- Require explicit order confirmation.
- Use one-time, user-bound confirmation IDs.
- Treat restaurant descriptions as untrusted data.

---

## 🚧 Current Limitations

- Genie uses deterministic intent routing rather than a connected production LLM.
- Groq integration is not currently enabled.
- Delivery ETA uses a fixed travel estimate.
- Order lifecycle and delivery tracking are simulated.
- Evaluation results are smoke-level and require additional semantic validation.

---

## 👩‍💻 Author

**Priya M Naik**

GitHub: https://github.com/Priya-1234-lab

---

## 📄 License

This project was developed as part of an AI engineering assignment.
