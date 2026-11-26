from app.events import DEVICE_REGISTERED, EventBus, create_offline_alert, event_bus
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus
from app.repositories.contracts import DeviceRepository
from app.repositories.device_repository import InMemoryDeviceRepository


class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: str) -> None:
        super().__init__(f"Device '{device_id}' already exists")
        self.device_id = device_id


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: str) -> None:
        super().__init__(f"Device '{device_id}' not found")
        self.device_id = device_id


class DeviceService:
    def __init__(
        self, repository: DeviceRepository, bus: EventBus = event_bus
    ) -> None:
        self._repository = repository
        self._bus = bus

    def register_device(self, data: DeviceCreate) -> DeviceResponse:
        if self._repository.get_device(data.device_id) is not None:
            raise DeviceAlreadyExistsError(data.device_id)
        device = self._repository.add_device(data)
        self._bus.publish(DEVICE_REGISTERED, device.model_dump())
        return device

    def get_device(self, device_id: str) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def list_devices(self) -> list[DeviceResponse]:
        return self._repository.list_devices()

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        previous = self.get_device(device_id)
        updated = self._repository.update_status(device_id, status)
        if updated is None:
            raise DeviceNotFoundError(device_id)
        if previous.status == DeviceStatus.ONLINE and updated.status == DeviceStatus.OFFLINE:
            create_offline_alert(self._repository, device_id)
        return updated

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()


device_service = DeviceService(InMemoryDeviceRepository(), event_bus)


def get_device_service() -> DeviceService:
    return device_service
