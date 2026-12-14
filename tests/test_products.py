from tests.conftest import ADMIN


def test_create_and_get_product(client, make_product):
    p = make_product(name="Keyboard", price=49.99, stock=3)
    r = client.get(f"/products/{p['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "Keyboard"
    assert r.json()["price"] == 49.99


def test_create_product_requires_admin_key(client):
    r = client.post("/products", json={"name": "X", "price": 1.0, "stock": 1})
    assert r.status_code == 401
    r = client.post("/products", headers={"X-Admin-Key": "wrong"},
                    json={"name": "X", "price": 1.0, "stock": 1})
    assert r.status_code == 401


def test_product_validation(client):
    # price must be > 0, stock must be >= 0
    assert client.post("/products", headers=ADMIN,
                       json={"name": "X", "price": 0, "stock": 1}).status_code == 422
    assert client.post("/products", headers=ADMIN,
                       json={"name": "X", "price": -5, "stock": 1}).status_code == 422
    assert client.post("/products", headers=ADMIN,
                       json={"name": "X", "price": 5, "stock": -1}).status_code == 422


def test_update_and_delete_product(client, make_product):
    p = make_product()
    r = client.put(f"/products/{p['id']}", headers=ADMIN, json={"price": 12.5, "stock": 9})
    assert r.status_code == 200
    assert r.json()["price"] == 12.5 and r.json()["stock"] == 9
    assert client.delete(f"/products/{p['id']}", headers=ADMIN).status_code == 204
    assert client.get(f"/products/{p['id']}").status_code == 404


def test_search_filter_and_pagination(client, make_product):
    cat = client.post("/categories", headers=ADMIN, json={"name": "Electronics"}).json()
    make_product(name="Wireless Mouse", price=25.0, stock=10, category_id=cat["id"])
    make_product(name="Wired Mouse", price=15.0, stock=0, category_id=cat["id"])
    make_product(name="Novel", price=9.99, stock=4)

    # search
    r = client.get("/products", params={"search": "mouse"}).json()
    assert r["total"] == 2
    # category filter
    r = client.get("/products", params={"category_id": cat["id"]}).json()
    assert r["total"] == 2
    # price range
    r = client.get("/products", params={"min_price": 10, "max_price": 20}).json()
    assert r["total"] == 1 and r["items"][0]["name"] == "Wired Mouse"
    # in-stock filter
    r = client.get("/products", params={"in_stock": True}).json()
    assert r["total"] == 2
    assert all(i["stock"] > 0 for i in r["items"])
    # pagination
    r = client.get("/products", params={"page": 2, "page_size": 2}).json()
    assert r["total"] == 3 and len(r["items"]) == 1 and r["page"] == 2


def test_category_crud_and_duplicate(client):
    r = client.post("/categories", headers=ADMIN, json={"name": "Books", "description": "d"})
    assert r.status_code == 201
    cat_id = r.json()["id"]
    assert client.post("/categories", headers=ADMIN, json={"name": "Books"}).status_code == 409
    assert client.get(f"/categories/{cat_id}").json()["name"] == "Books"
    r = client.put(f"/categories/{cat_id}", headers=ADMIN, json={"description": "updated"})
    assert r.json()["description"] == "updated"
    assert client.delete(f"/categories/{cat_id}", headers=ADMIN).status_code == 204
    assert client.get(f"/categories/{cat_id}").status_code == 404
