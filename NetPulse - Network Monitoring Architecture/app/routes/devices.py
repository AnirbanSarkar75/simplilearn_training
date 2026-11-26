from fastapi import APIRouter, Depends, HTTPException, status

from app.models import DeviceCreate, DeviceResponse, StatusUpdate
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
    get_device_service,
)

router = APIRouter(prefix="/devices", tags=["devices"])


@router.post("", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
def create_device(
    data: DeviceCreate, service: DeviceService = Depends(get_device_service)
) -> DeviceResponse:
    try:
        return service.register_device(data)
    except DeviceAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("", response_model=list[DeviceResponse])
def list_devices(
    service: DeviceService = Depends(get_device_service),
) -> list[DeviceResponse]:
    return service.list_devices()


@router.get("/{device_id}", response_model=DeviceResponse)
def get_device(
    device_id: str, service: DeviceService = Depends(get_device_service)
) -> DeviceResponse:
    try:
        return service.get_device(device_id)
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.patch("/{device_id}/status", response_model=DeviceResponse)
def update_device_status(
    device_id: str,
    data: StatusUpdate,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    try:
        return service.update_status(device_id, data.status)
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
