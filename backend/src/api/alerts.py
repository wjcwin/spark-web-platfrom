"""Alert channel API endpoints."""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.services.alert_service import AlertService
from src.models.alert_channel import AlertChannel

router = APIRouter()


class AlertChannelCreate(BaseModel):
    """Alert channel creation request."""

    name: str
    type: str
    config: dict[str, Any]


class AlertChannelUpdate(BaseModel):
    """Alert channel update request."""

    name: str | None = None
    config: dict[str, Any] | None = None


class AlertChannelResponse(BaseModel):
    """Alert channel response."""

    id: str
    name: str
    type: str
    config: dict[str, Any]
    verified: bool
    created_at: str

    class Config:
        from_attributes = True


def channel_to_response(channel: AlertChannel) -> AlertChannelResponse:
    return AlertChannelResponse(
        id=channel.id,
        name=channel.name,
        type=channel.type,
        config=channel.config,
        verified=channel.verified,
        created_at=channel.created_at.isoformat() if channel.created_at else "",
    )


@router.get("", response_model=list[AlertChannelResponse])
async def list_alerts(
    session: AsyncSession = Depends(get_async_session),
):
    """List all alert channels."""
    service = AlertService(session)
    channels = await service.list_channels()
    return [channel_to_response(c) for c in channels]


@router.post("", response_model=AlertChannelResponse, status_code=201)
async def create_alert(
    request: AlertChannelCreate,
    session: AsyncSession = Depends(get_async_session),
):
    """Add a new alert channel."""
    service = AlertService(session)
    channel = await service.create_channel(
        name=request.name,
        channel_type=request.type,
        config=request.config,
    )
    return channel_to_response(channel)


@router.get("/{alert_id}", response_model=AlertChannelResponse)
async def get_alert(
    alert_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get alert channel details."""
    service = AlertService(session)
    channel = await service.get_channel(alert_id)

    if not channel:
        raise HTTPException(status_code=404, detail="Alert channel not found")

    return channel_to_response(channel)


@router.put("/{alert_id}", response_model=AlertChannelResponse)
async def update_alert(
    alert_id: str,
    request: AlertChannelUpdate,
    session: AsyncSession = Depends(get_async_session),
):
    """Update an alert channel."""
    service = AlertService(session)

    updates = request.model_dump(exclude_unset=True)
    channel = await service.update_channel(alert_id, **updates)

    if not channel:
        raise HTTPException(status_code=404, detail="Alert channel not found")

    return channel_to_response(channel)


@router.delete("/{alert_id}", status_code=204)
async def delete_alert(
    alert_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Delete an alert channel."""
    service = AlertService(session)
    deleted = await service.delete_channel(alert_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Alert channel not found")


@router.post("/{alert_id}/verify")
async def verify_alert(
    alert_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Verify an alert channel."""
    service = AlertService(session)
    success = await service.verify_channel(alert_id)

    if not success:
        raise HTTPException(status_code=400, detail="Verification failed")

    return {"status": "verified"}