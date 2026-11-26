from typing import List

from pydantic import BaseModel, Field


class OrderItem(BaseModel):
    name: str = Field(..., min_length=1)
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., ge=0)


class OrderRequest(BaseModel):
    customer_name: str = Field(..., min_length=1)
    items: List[OrderItem] = Field(..., min_length=1)


class OrderResponse(BaseModel):
    order_id: int
    customer_name: str
    items: List[OrderItem]
    total: float


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1)
    price: float = Field(..., gt=0)
    stock: int = Field(0, ge=0)


class Product(ProductCreate):
    id: int
