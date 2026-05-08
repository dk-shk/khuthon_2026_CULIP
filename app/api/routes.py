from fastapi import APIRouter
from app.api.auth import router as auth_router
from app.api.items import router as items_router
from app.api.briefings import router as briefings_router
from app.api.factcheck import router as factcheck_router
from app.api.applications import router as applications_router
from app.api.dashboard import router as dashboard_router
from app.api.youtube import router as youtube_router
from app.api.ad_performance import router as ad_performance_router
from app.api.creators import router as creators_router
from app.api.tags import router as tags_router
from app.api.ai import router as ai_router
from app.api.chat import router as chat_router

router = APIRouter()
router.include_router(auth_router)
router.include_router(items_router)
router.include_router(briefings_router)
router.include_router(factcheck_router)
router.include_router(applications_router)
router.include_router(dashboard_router)
router.include_router(youtube_router)
router.include_router(ad_performance_router)
router.include_router(creators_router)
router.include_router(tags_router)
router.include_router(ai_router)
router.include_router(chat_router)
