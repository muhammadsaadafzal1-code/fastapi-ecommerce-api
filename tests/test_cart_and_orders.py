from tests.conftest import ADMIN, ALICE, BOB


def test_cart_flow(client, make_product):
    a = make_product(name="A", price=10.0, stock=5)
    b = make_product(name="B", price=2.5, stock=5)

    r = client.post("/cart/items", headers=ALICE, json={"product_id": a["id"], "quantity": 2})
    assert r.status_code == 201
    assert r.json()["total"] == 20.0 and r.json()["item_count"] == 2

    # adding the same product again merges quantity
    r = client.post("/cart/items", headers=ALICE, json={"product_id": a["id"], "quantity": 1})
    assert r.json()["items"][0]["quantity"] == 3

    r = client.post("/cart/items", headers=ALICE, json={"product_id": b["id"], "quantity": 4})
    assert r.json()["total"] == 40.0  # 3*10 + 4*2.5

    # update quantity
    r = client.put(f"/cart/items/{b['id']}", headers=ALICE, json={"quantity": 1})
    assert r.json()["total"] == 32.5

    # remove item
    r = client.delete(f"/cart/items/{b['id']}", headers=ALICE)
    assert len(r.json()["items"]) == 1

    # carts are isolated per user
    assert client.get("/cart", headers=BOB).json()["items"] == []
    assert client.get("/cart", headers=ALICE).json()["item_count"] == 3


def test_cart_rejects_over_stock_and_bad_quantity(client, make_product):
    p = make_product(stock=2)
    r = client.post("/cart/items", headers=ALICE, json={"product_id": p["id"], "quantity": 3})
    assert r.status_code == 400
    r = client.post("/cart/items", headers=ALICE, json={"product_id": p["id"], "quantity": 0})
    assert r.status_code == 422
    r = client.post("/cart/items", headers=ALICE, json={"product_id": 9999, "quantity": 1})
    assert r.status_code == 404


def test_checkout_success_deducts_stock_and_clears_cart(client, make_product):
    p = make_product(name="Mouse", price=25.0, stock=5)
    client.post("/cart/items", headers=ALICE, json={"product_id": p["id"], "quantity": 2})

    r = client.post("/orders/checkout", headers=ALICE,
                    json={"customer_name": "Alice", "customer_email": "alice@example.com"})
    assert r.status_code == 201
    order = r.json()
    assert order["total"] == 50.0
    assert order["status"] == "pending"
    assert order["items"][0]["product_name"] == "Mouse"
    assert order["items"][0]["unit_price"] == 25.0

    # stock deducted 5 -> 3, cart cleared
    assert client.get(f"/products/{p['id']}").json()["stock"] == 3
    assert client.get("/cart", headers=ALICE).json()["items"] == []


def test_checkout_empty_cart_rejected(client):
    r = client.post("/orders/checkout", headers=ALICE,
                    json={"customer_name": "Alice", "customer_email": "alice@example.com"})
    assert r.status_code == 400


def test_checkout_out_of_stock_rejected(client, make_product):
    """Stock drops after item is in cart -> checkout must refuse, not oversell."""
    p = make_product(name="Rare", price=99.0, stock=2)
    client.post("/cart/items", headers=ALICE, json={"product_id": p["id"], "quantity": 2})
    # admin reduces stock (e.g. sold elsewhere) before checkout
    client.put(f"/products/{p['id']}", headers=ADMIN, json={"stock": 1})

    r = client.post("/orders/checkout", headers=ALICE,
                    json={"customer_name": "Alice", "customer_email": "alice@example.com"})
    assert r.status_code == 400
    assert "Insufficient stock" in r.json()["detail"]
    # stock untouched and cart preserved so the customer can adjust
    assert client.get(f"/products/{p['id']}").json()["stock"] == 1
    assert client.get("/cart", headers=ALICE).json()["item_count"] == 2


def test_order_history_and_status_update(client, make_product):
    p = make_product(price=10.0, stock=10)
    for _ in range(2):
        client.post("/cart/items", headers=ALICE, json={"product_id": p["id"], "quantity": 1})
        client.post("/orders/checkout", headers=ALICE,
                    json={"customer_name": "Alice", "customer_email": "alice@example.com"})

    history = client.get("/orders", headers=ALICE).json()
    assert len(history) == 2
    assert history[0]["id"] > history[1]["id"]  # newest first
    assert client.get("/orders", headers=BOB).json() == []  # isolated per user

    order_id = history[0]["id"]
    # status update is admin-only
    assert client.patch(f"/orders/{order_id}/status", json={"status": "paid"}).status_code == 401
    r = client.patch(f"/orders/{order_id}/status", headers=ADMIN, json={"status": "shipped"})
    assert r.status_code == 200 and r.json()["status"] == "shipped"
    # invalid status rejected by validation
    assert client.patch(f"/orders/{order_id}/status", headers=ADMIN,
                        json={"status": "teleported"}).status_code == 422
