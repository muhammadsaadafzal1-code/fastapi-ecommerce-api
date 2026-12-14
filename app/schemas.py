"""Pydantic request/response schemas with validation rules."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# --- Categories -----------------------------------------------------------
class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = ""


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None


class CategoryOut(BaseModel):
    id: int
    name: str
    description: str

    model_config = {"from_attributes": True}


# --- Products -------------------------------------------------------------
class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    price: float = Field(..., gt=0, description="Must be greater than 0")
    stock: int = Field(0, ge=0, description="Must be 0 or more")
    category_id: Optional[int] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    stock: Optional[int] = Field(None, ge=0)
    category_id: Optional[int] = None


class ProductOut(BaseModel):
    id: int
    name: str
    description: str
    price: float
    stock: int
    category_id: Optional[int] = None

    model_config = {"from_attributes": True}


class ProductPage(BaseModel):
    items: List[ProductOut]
    total: int
    page: int
    page_size: int


# --- Cart -----------------------------------------------------------------
class CartItemAdd(BaseModel):
    product_id: int
    quantity: int = Field(1, ge=1, description="Must be at least 1")


class CartItemUpdate(BaseModel):
    quantity: int = Field(..., ge=1)


class CartLineOut(BaseModel):
    product_id: int
    product_name: str
    unit_price: float
    quantity: int
    line_total: float


class CartOut(BaseModel):
    user_id: str
    items: List[CartLineOut]
    total: float
    item_count: int


# --- Orders ---------------------------------------------------------------
class CheckoutRequest(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=200)
    customer_email: str = Field(..., min_length=3, max_length=200)


class OrderStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(pending|paid|shipped|delivered|cancelled)$")


class OrderItemOut(BaseModel):
    product_id: int
    product_name: str
    unit_price: float
    quantity: int

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: int
    user_id: str
    customer_name: str
    customer_email: str
    status: str
    total: float
    created_at: datetime
    items: List[OrderItemOut]

    model_config = {"from_attributes": True}
