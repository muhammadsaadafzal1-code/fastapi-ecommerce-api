# FastAPI E-Commerce API

A complete e-commerce backend built with **FastAPI + SQLAlchemy + Pydantic**: product catalogue with search/filters/pagination, categories, per-user shopping carts, checkout with stock deduction, and order history with admin status management. SQLite by default (zero setup), switchable to any SQLAlchemy database via `DATABASE_URL`. Fully covered by a pytest suite using FastAPI's `TestClient`.

## Features

- **Products** — CRUD, text search (name/description), filter by category, price range and in-stock, pagination (`page`, `page_size`)
- **Categories** — CRUD with duplicate-name protection; deleting a category detaches (does not delete) its products
- **Cart** — add / update quantity / remove / clear, with line totals and cart total; over-stock quantities are rejected
- **Checkout & orders** — validates stock for every line, deducts stock, snapshots product name/price onto the order, clears the cart — all in one transaction; order history per user; admin order-status updates (`pending → paid → shipped → delivered`, or `cancelled`)
- **Validation** — Pydantic enforces `price > 0`, `stock >= 0`, `quantity >= 1`, valid order statuses
- **Admin protection** — write endpoints require an `X-Admin-Key` header checked against the `ADMIN_API_KEY` environment variable
- **Sample data** — 6 products across 3 categories seeded automatically on first startup (only when the database is empty), or manually via `python -m app.seed`
- **Tests** — 12 pytest tests covering product CRUD/search/filters, cart flow, checkout with stock deduction, out-of-stock rejection, and order history

## Architecture

```
app/
├── main.py            # FastAPI app, router registration, startup seeding
├── database.py        # engine, session factory, get_db dependency
├── models.py          # SQLAlchemy models: Category, Product, CartItem, Order, OrderItem
├── schemas.py         # Pydantic request/response models + validation rules
├── deps.py            # X-Admin-Key check, X-User-Id identity
├── seed.py            # sample data (python -m app.seed)
└── routers/
    ├── products.py    # product CRUD + search/filter/pagination
    ├── categories.py  # category CRUD
    ├── cart.py        # cart operations + totals
    └── orders.py      # checkout, order history, status updates
tests/
├── conftest.py        # isolated test DB + fixtures
├── test_products.py
└── test_cart_and_orders.py
```

Requests flow: router → Pydantic schema validation → SQLAlchemy session (injected via `get_db`) → response schema. Checkout runs as a single transaction: if any line lacks stock, nothing is deducted and the cart is preserved.

## Identity model (read this)

There is **no account system** in this project — deliberately, to keep the focus on the commerce logic:

- **Cart / orders** are identified by an `X-User-Id` header (any string, e.g. `alice`). Omit it and you share the `guest` cart.
- **Admin writes** (create/update/delete products & categories, order-status changes) require `X-Admin-Key` matching the `ADMIN_API_KEY` env var (local-demo default: `dev-admin-key` — change it before any real deployment).

## Setup

Requires Python 3.10+.

```bash
git clone https://github.com/muhammadsaadafzal1-code/fastapi-ecommerce-api.git
cd fastapi-ecommerce-api
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # optional; defaults work as-is
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for interactive Swagger UI. Sample products are seeded on first startup.

### Docker

```bash
docker build -t fastapi-ecommerce-api .
docker run -p 8000:8000 -e ADMIN_API_KEY=change-me fastapi-ecommerce-api
```

## Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | — | Health check |
| GET | `/products` | — | List products: `search`, `category_id`, `min_price`, `max_price`, `in_stock`, `page`, `page_size` |
| GET | `/products/{id}` | — | Get one product |
| POST | `/products` | Admin | Create product |
| PUT | `/products/{id}` | Admin | Update product (partial) |
| DELETE | `/products/{id}` | Admin | Delete product |
| GET | `/categories` | — | List categories |
| GET | `/categories/{id}` | — | Get one category |
| POST | `/categories` | Admin | Create category |
| PUT | `/categories/{id}` | Admin | Update category |
| DELETE | `/categories/{id}` | Admin | Delete category (products detached) |
| GET | `/cart` | User | View cart with totals |
| POST | `/cart/items` | User | Add item (merges quantity if already present) |
| PUT | `/cart/items/{product_id}` | User | Set item quantity |
| DELETE | `/cart/items/{product_id}` | User | Remove item |
| DELETE | `/cart` | User | Clear cart |
| POST | `/orders/checkout` | User | Checkout cart → creates order, deducts stock |
| GET | `/orders` | User | Order history (newest first) |
| GET | `/orders/{id}` | User | Get one of your orders |
| PATCH | `/orders/{id}/status` | Admin | Update order status |

"User" = send `X-User-Id: <name>`; "Admin" = send `X-Admin-Key: <key>`.

## Example end-to-end flow

```bash
BASE=http://127.0.0.1:8000

# 1. Browse / search the catalogue (seeded sample data)
curl "$BASE/products?search=mouse&in_stock=true"

# 2. Admin creates a product
curl -X POST "$BASE/products" \
  -H "Content-Type: application/json" -H "X-Admin-Key: dev-admin-key" \
  -d '{"name": "Desk Lamp", "description": "LED desk lamp", "price": 29.99, "stock": 10}'

# 3. Alice adds 2 units of product 1 to her cart
curl -X POST "$BASE/cart/items" \
  -H "Content-Type: application/json" -H "X-User-Id: alice" \
  -d '{"product_id": 1, "quantity": 2}'

# 4. View the cart (line totals + grand total)
curl "$BASE/cart" -H "X-User-Id: alice"

# 5. Checkout — creates the order and deducts stock
curl -X POST "$BASE/orders/checkout" \
  -H "Content-Type: application/json" -H "X-User-Id: alice" \
  -d '{"customer_name": "Alice", "customer_email": "alice@example.com"}'

# 6. Order history
curl "$BASE/orders" -H "X-User-Id: alice"

# 7. Admin marks order 1 as shipped
curl -X PATCH "$BASE/orders/1/status" \
  -H "Content-Type: application/json" -H "X-Admin-Key: dev-admin-key" \
  -d '{"status": "shipped"}'
```

## Testing

```bash
pip install -r requirements.txt
pytest -v
```

Tests run against an isolated in-memory SQLite database (dependency-overridden `get_db`), so they never touch your dev database. Coverage: product CRUD + admin-key enforcement + validation, search/category/price/in-stock filters + pagination, category CRUD, cart add/merge/update/remove + per-user isolation, checkout success with stock deduction and cart clearing, empty-cart and out-of-stock checkout rejection, order history and admin status updates.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./ecommerce.db` | Any SQLAlchemy URL (e.g. PostgreSQL) |
| `ADMIN_API_KEY` | `dev-admin-key` | Value required in the `X-Admin-Key` header |

## Honest simplifications

This is a portfolio project, and these trade-offs are intentional and documented rather than hidden:

- **No user accounts / JWT** — cart identity is a caller-supplied `X-User-Id` header; admin access is a single shared key. A production system would use real authentication and per-user authorization.
- **No payments** — checkout creates a `pending` order; no payment gateway is integrated.
- **Prices are floats** — fine for a demo; production money handling should use integer minor units or `Decimal`.
- **SQLite + `create_all`** — no Alembic migrations; tables are created on startup. `DATABASE_URL` can point at PostgreSQL, but migrations would be the next step.
- **No stock reservation** — stock is checked at cart-add and again at checkout; two simultaneous checkouts are handled by the checkout-time check, not by locking/reservations.

## Author

Built by **Muhammad Saad Afzal** — [github.com/muhammadsaadafzal1-code](https://github.com/muhammadsaadafzal1-code)
