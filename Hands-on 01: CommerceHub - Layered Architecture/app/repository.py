from typing import Dict, List, Optional, Protocol

from app.models import OrderResponse, Product, ProductCreate


class OrderRepository(Protocol):
    def save(self, order: OrderResponse) -> OrderResponse: ...

    def list_all(self) -> List[OrderResponse]: ...


class InMemoryOrderRepository:
    def __init__(self) -> None:
        self._orders: List[OrderResponse] = []
        self._next_id = 1

    def save(self, order: OrderResponse) -> OrderResponse:
        # Any incoming order_id is replaced with the next sequential id.
        saved = order.model_copy(update={"order_id": self._next_id})
        self._orders.append(saved)
        self._next_id += 1
        return saved

    def list_all(self) -> List[OrderResponse]:
        return list(self._orders)


class ProductRepository:
    def __init__(self) -> None:
        self._products: Dict[int, Product] = {}
        self._next_id = 1

    def list_all(self) -> List[Product]:
        return list(self._products.values())

    def get(self, product_id: int) -> Optional[Product]:
        return self._products.get(product_id)

    def add(self, data: ProductCreate) -> Product:
        product = Product(id=self._next_id, **data.model_dump())
        self._products[product.id] = product
        self._next_id += 1
        return product

    def delete(self, product_id: int) -> bool:
        return self._products.pop(product_id, None) is not None
