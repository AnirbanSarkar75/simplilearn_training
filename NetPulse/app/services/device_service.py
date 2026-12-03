import structlog

from app.events import create_offline_alert
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummary,
    DeviceType,
)
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger(__name__)
DEFAULT_PAGE_SIZE = 20


class DeviceAlreadyExistsError(ValueError):
    pass


class DeviceNotFoundError(LookupError):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        if self._repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)
        registered = self._repository.add_device(device)
        logger.info("device_registered", device_id=device.device_id)
        return registered

    def list_devices(
        self,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[DeviceResponse]:
        devices = self._repository.list_devices()
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [
                device for device in devices if device.device_type == device_type
            ]
        if search:
            term = search.casefold()
            devices = [
                device
                for device in devices
                if term in device.device_id.casefold()
                or term in device.name.casefold()
                or term in device.ip_address
            ]
        devices.sort(key=lambda device: device.device_id)
        if limit is None and offset is None:
            return devices
        start = offset or 0
        size = limit if limit is not None else DEFAULT_PAGE_SIZE
        return devices[start : start + size]

    def get_device_summary(self) -> DeviceSummary:
        devices = self._repository.list_devices()
        status_counts = {"online": 0, "offline": 0}
        device_types: set[str] = set()

        for device in devices:
            status_counts[device.status] += 1
            device_types.add(device.device_type)

        return DeviceSummary(
            total_devices=len(devices),
            online_count=status_counts["online"],
            offline_count=status_counts["offline"],
            device_types=sorted(device_types),
        )

    def get(self, device_id: str) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(
        self,
        device_id: str,
        new_status: DeviceStatus,
    ) -> DeviceResponse:
        device = self.get(device_id)
        updated_device = self._repository.update_status(device_id, new_status)
        if device.status != new_status:
            logger.info(
                "device_status_changed",
                device_id=device_id,
                old_status=device.status,
                new_status=new_status,
            )
        if device.status == "online" and new_status == "offline":
            create_offline_alert(self._repository, device_id)
            logger.info("offline_alert_created", device_id=device_id)
        return updated_device

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()