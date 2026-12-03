from fastapi import APIRouter, Depends, Query, status
import structlog

from app.db.dependencies import get_device_service
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummary,
    DeviceType,
    StatusUpdate,
)
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe


router = APIRouter()
logger = structlog.get_logger(__name__)


def require_device(
    device_id: str,
    service: DeviceService = Depends(get_device_service),
) -> None:
    service.get(device_id)


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "A device with this ID already exists."}},
)
def register_device(
    device: DeviceCreate,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    logger.info("device_registration_requested", device_id=device.device_id)
    return service.register(device)


@router.get("/devices/summary", response_model=DeviceSummary)
def get_device_summary(
    service: DeviceService = Depends(get_device_service),
) -> DeviceSummary:
    return service.get_device_summary()


@router.get(
    "/devices/{device_id}/probe",
    responses={404: {"description": "The device does not exist."}},
)
async def probe_device(
    device_id: str,
    device: None = Depends(require_device),
) -> dict[str, str | bool]:
    return await simulate_device_probe(device_id)


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices(
    device_status: DeviceStatus | None = Query(default=None, alias="status"),
    device_type: DeviceType | None = None,
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int | None = Query(default=None, ge=0),
    service: DeviceService = Depends(get_device_service),
) -> list[DeviceResponse]:
    return service.list_devices(device_status, device_type, search, limit, offset)


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "The device does not exist."}},
)
def get_device(
    device_id: str,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    return service.get(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "The device does not exist."}},
)
def update_device_status(
    device_id: str,
    update: StatusUpdate,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    return service.update_status(device_id, update.status)


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(
    service: DeviceService = Depends(get_device_service),
) -> list[AlertResponse]:
    return service.list_alerts()