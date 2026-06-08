from fastapi import APIRouter

from app.api.routes_admin import router as admin_router
from app.api.routes_auth import router as auth_router
from app.api.routes_enrollments import router as enrollments_router
from app.api.routes_events import router as events_router
from app.api.routes_feedback import router as feedback_router
from app.api.routes_materials import router as materials_router
from app.api.routes_notifications import router as notifications_router
from app.api.routes_recommendations import router as recommendations_router

api_router = APIRouter()
api_router.include_router(admin_router, tags=["admin"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(events_router, prefix="/events", tags=["events"])
api_router.include_router(enrollments_router, tags=["enrollments"])
api_router.include_router(feedback_router, tags=["feedback"])
api_router.include_router(materials_router, tags=["materials"])
api_router.include_router(notifications_router, tags=["notifications"])
api_router.include_router(recommendations_router, tags=["recommendations"])
