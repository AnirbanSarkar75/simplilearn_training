from typing import List

from app.models import OrderItem, OrderRequest, OrderResponse, Product, ProductCreate
from app.repository import OrderRepository, ProductRepository


class OrderService:
    def __init__(self, repository: OrderRepository) -> None:
        self._repository = repository

    def calculate_total(self, items: List[OrderItem]) -> float:
        return round(sum(item.quantity * item.unit_price for item in items), 2)

    def create_order(self, request: OrderRequest) -> OrderResponse:
        order = OrderResponse(
            order_id=0,  # assigned by the repository
            customer_name=request.customer_name,
            items=request.items,
            total=self.calculate_total(request.items),
        )
        return self._repository.save(order)

    def list_orders(self) -> List[OrderResponse]:
        return self._repository.list_all()


class ProductNotFoundError(Exception):
    pass


class DuplicateProductError(Exception):
    pass


class ProductService:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    def list_products(self) -> List[Product]:
        return self._repository.list_all()

    def get_product(self, product_id: int) -> Product:
        product = self._repository.get(product_id)
        if product is None:
            raise ProductNotFoundError(f"Product {product_id} not found")
        return product

    def create_product(self, data: ProductCreate) -> Product:
        name = data.name.strip().lower()
        if any(p.name.strip().lower() == name for p in self._repository.list_all()):
            raise DuplicateProductError(f"Product '{data.name}' already exists")
        return self._repository.add(data)

    def delete_product(self, product_id: int) -> None:
        if not self._repository.delete(product_id):
            raise ProductNotFoundError(f"Product {product_id} not found")
