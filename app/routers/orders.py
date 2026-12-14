"""Checkout and orders.

Checkout validates stock for every cart line, deducts stock, snapshots
product name/price onto the order, and clears the cart — all in one
transaction, so a failure leaves stock and cart untouched.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_user_id, require_admin

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/checkout", response_model=schemas.OrderOut, status_code=201)
def checkout(payload: schemas.CheckoutRequest,
             user_id: str = Depends(get_user_id), db: Session = Depends(get_db)):
    rows = db.query(models.CartItem).filter(models.CartItem.user_id == user_id).all()
    if not rows:
        raise HTTPException(status_code=400, detail="Cart is empty")

    for row in rows:
        if row.quantity > row.product.stock:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for '{row.product.name}': "
                       f"requested {row.quantity}, available {row.product.stock}",
            )

    total = round(sum(r.product.price * r.quantity for r in rows), 2)
    order = models.Order(
        user_id=user_id,
        customer_name=payload.customer_name,
        customer_email=payload.customer_email,
        status="pending",
        total=total,
    )
    db.add(order)
    db.flush()  # assign order.id before adding items

    for row in rows:
        row.product.stock -= row.quantity
        db.add(models.OrderItem(
            order_id=order.id,
            product_id=row.product_id,
            product_name=row.product.name,
            unit_price=row.product.price,
            quantity=row.quantity,
        ))
        db.delete(row)

    db.commit()
    db.refresh(order)
    return order


@router.get("", response_model=list[schemas.OrderOut])
def order_history(user_id: str = Depends(get_user_id), db: Session = Depends(get_db)):
    """Orders for the X-User-Id caller, newest first."""
    return (
        db.query(models.Order)
        .filter(models.Order.user_id == user_id)
        .order_by(models.Order.id.desc())
        .all()
    )


@router.get("/{order_id}", response_model=schemas.OrderOut)
def get_order(order_id: int, user_id: str = Depends(get_user_id), db: Session = Depends(get_db)):
    order = db.get(models.Order, order_id)
    if not order or order.user_id != user_id:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.patch("/{order_id}/status", response_model=schemas.OrderOut, dependencies=[Depends(require_admin)])
def update_order_status(order_id: int, payload: schemas.OrderStatusUpdate, db: Session = Depends(get_db)):
    """Admin-only: move an order through pending -> paid -> shipped -> delivered (or cancelled)."""
    order = db.get(models.Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    order.status = payload.status
    db.commit()
    db.refresh(order)
    return order
