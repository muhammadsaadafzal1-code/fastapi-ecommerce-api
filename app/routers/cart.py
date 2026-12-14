"""Shopping cart, identified by the X-User-Id header (default: 'guest')."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_user_id

router = APIRouter(prefix="/cart", tags=["cart"])


def cart_view(db: Session, user_id: str) -> schemas.CartOut:
    rows = (
        db.query(models.CartItem)
        .filter(models.CartItem.user_id == user_id)
        .order_by(models.CartItem.id)
        .all()
    )
    lines, total, count = [], 0.0, 0
    for row in rows:
        line_total = round(row.product.price * row.quantity, 2)
        lines.append(schemas.CartLineOut(
            product_id=row.product_id,
            product_name=row.product.name,
            unit_price=row.product.price,
            quantity=row.quantity,
            line_total=line_total,
        ))
        total += line_total
        count += row.quantity
    return schemas.CartOut(user_id=user_id, items=lines, total=round(total, 2), item_count=count)


@router.get("", response_model=schemas.CartOut)
def view_cart(user_id: str = Depends(get_user_id), db: Session = Depends(get_db)):
    return cart_view(db, user_id)


@router.post("/items", response_model=schemas.CartOut, status_code=201)
def add_item(payload: schemas.CartItemAdd, user_id: str = Depends(get_user_id), db: Session = Depends(get_db)):
    product = db.get(models.Product, payload.product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    row = (
        db.query(models.CartItem)
        .filter(models.CartItem.user_id == user_id, models.CartItem.product_id == payload.product_id)
        .first()
    )
    new_qty = (row.quantity if row else 0) + payload.quantity
    if new_qty > product.stock:
        raise HTTPException(
            status_code=400,
            detail=f"Only {product.stock} unit(s) of '{product.name}' in stock",
        )
    if row:
        row.quantity = new_qty
    else:
        db.add(models.CartItem(user_id=user_id, product_id=payload.product_id, quantity=payload.quantity))
    db.commit()
    return cart_view(db, user_id)


@router.put("/items/{product_id}", response_model=schemas.CartOut)
def update_item(product_id: int, payload: schemas.CartItemUpdate,
                user_id: str = Depends(get_user_id), db: Session = Depends(get_db)):
    row = (
        db.query(models.CartItem)
        .filter(models.CartItem.user_id == user_id, models.CartItem.product_id == product_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Product not in cart")
    if payload.quantity > row.product.stock:
        raise HTTPException(status_code=400, detail=f"Only {row.product.stock} unit(s) in stock")
    row.quantity = payload.quantity
    db.commit()
    return cart_view(db, user_id)


@router.delete("/items/{product_id}", response_model=schemas.CartOut)
def remove_item(product_id: int, user_id: str = Depends(get_user_id), db: Session = Depends(get_db)):
    row = (
        db.query(models.CartItem)
        .filter(models.CartItem.user_id == user_id, models.CartItem.product_id == product_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Product not in cart")
    db.delete(row)
    db.commit()
    return cart_view(db, user_id)


@router.delete("", response_model=schemas.CartOut)
def clear_cart(user_id: str = Depends(get_user_id), db: Session = Depends(get_db)):
    db.query(models.CartItem).filter(models.CartItem.user_id == user_id).delete()
    db.commit()
    return cart_view(db, user_id)
