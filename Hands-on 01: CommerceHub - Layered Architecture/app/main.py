from typing import List

from fastapi import FastAPI, status

from app.models import OrderRequest, OrderResponse
from app.repository import InMemoryOrderRepository
from app.service import OrderService

app = FastAPI(title="CommerceHub")

# Module-level instances so orders persist across requests.
order_repository = InMemoryOrderRepository()
order_service = OrderService(order_repository)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/orders", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(request: OrderRequest) -> OrderResponse:
    return order_service.create_order(request)


@app.get("/orders", response_model=List[OrderResponse], status_code=status.HTTP_200_OK)
def list_orders() -> List[OrderResponse]:
    return order_service.list_orders()
