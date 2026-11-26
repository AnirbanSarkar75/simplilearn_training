from collections import defaultdict
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Callable

from app.models import AlertResponse

if TYPE_CHECKING:
    from app.repositories.contracts import DeviceRepository

Handler = Callable[[dict[str, Any]], None]

DEVICE_REGISTERED = "device.registered"


class EventBus:
    """Simple in-process publish/subscribe bus."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[Handler]] = defaultdict(list)
        self.published: list[tuple[str, dict[str, Any]]] = []

    def subscribe(self, event_name: str, handler: Handler) -> None:
        self._handlers[event_name].append(handler)

    def publish(self, event_name: str, payload: dict[str, Any]) -> None:
        self.published.append((event_name, payload))
        for handler in self._handlers[event_name]:
            handler(payload)


event_bus = EventBus()


def create_offline_alert(repository: "DeviceRepository", device_id: str) -> None:
    alert = AlertResponse(
        device_id=device_id,
        message=f"Device '{device_id}' changed from online to offline",
        timestamp=datetime.now(timezone.utc),
    )
    repository.save_alert(alert)
