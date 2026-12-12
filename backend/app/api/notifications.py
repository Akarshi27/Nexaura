"""In-app notifications API endpoints."""

from typing import List

from fastapi import APIRouter, Depends, Query

from app.auth.security import get_current_user
from app.core.database import get_db
from app.core.errors import AppError
from app.models.schemas import NotificationModel, UserPublic
from app.services.notifications import list_notifications_for_user

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("", response_model=List[NotificationModel])
async def get_my_notifications(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: UserPublic = Depends(get_current_user),
) -> List[NotificationModel]:
    """List notifications for the authenticated user."""
    return list_notifications_for_user(current_user.user_id, limit=limit)


@router.get("/unread-count")
async def get_unread_count(
    current_user: UserPublic = Depends(get_current_user),
) -> dict:
    db = get_db()
    count = db.notifications.count_documents({"user_id": current_user.user_id, "read": False})
    return {"unread_count": count}


@router.post("/{notification_id}/read", response_model=NotificationModel)
async def mark_notification_read(
    notification_id: str,
    current_user: UserPublic = Depends(get_current_user),
) -> NotificationModel:
    db = get_db()
    doc = db.notifications.find_one({"notification_id": notification_id})
    if not doc:
        raise AppError(404, "NOTIFICATION_NOT_FOUND", "Notification not found.")
    if doc["user_id"] != current_user.user_id:
        raise AppError(403, "FORBIDDEN", "You can only mark your own notifications as read.")
    db.notifications.update_one({"notification_id": notification_id}, {"$set": {"read": True}})
    updated = db.notifications.find_one({"notification_id": notification_id})
    return NotificationModel(**{k: v for k, v in updated.items() if k != "_id"})


@router.post("/read-all")
async def mark_all_notifications_read(
    current_user: UserPublic = Depends(get_current_user),
) -> dict:
    db = get_db()
    res = db.notifications.update_many(
        {"user_id": current_user.user_id, "read": False},
        {"$set": {"read": True}},
    )
    return {"marked_read": res.modified_count}
