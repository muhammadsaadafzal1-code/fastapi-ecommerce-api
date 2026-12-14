"""Seed a few sample categories/products if the database is empty.

Run with:  python -m app.seed
Also called automatically on startup (only inserts when no products exist).
"""
from . import models
from .database import Base, SessionLocal, engine

SAMPLE = [
    ("Electronics", "Phones, laptops and accessories", [
        ("Wireless Mouse", "2.4 GHz wireless mouse with USB receiver", 24.99, 50),
        ("Mechanical Keyboard", "Hot-swappable switches, RGB backlight", 79.50, 30),
        ("USB-C Hub", "7-in-1 hub with HDMI and card reader", 39.99, 0),
    ]),
    ("Books", "Fiction and non-fiction", [
        ("Clean Code", "A handbook of agile software craftsmanship", 34.99, 20),
        ("The Pragmatic Programmer", "Your journey to mastery", 44.99, 15),
    ]),
    ("Home", "Everyday home essentials", [
        ("Ceramic Mug", "350 ml stoneware mug", 12.00, 100),
    ]),
]


def seed(db) -> int:
    """Insert sample data if there are no products yet. Returns count added."""
    if db.query(models.Product).count() > 0:
        return 0
    added = 0
    for cat_name, cat_desc, products in SAMPLE:
        category = models.Category(name=cat_name, description=cat_desc)
        db.add(category)
        db.flush()
        for name, desc, price, stock in products:
            db.add(models.Product(name=name, description=desc, price=price,
                                  stock=stock, category_id=category.id))
            added += 1
    db.commit()
    return added


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        print(f"Seeded {seed(session)} products (0 means data already existed).")
    finally:
        session.close()
