from fastapi import APIRouter

from app.api.v1.routes import health, history, me, profile, translate

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(me.router, tags=["profile"])
router.include_router(profile.router, tags=["profile"])
router.include_router(history.router, tags=["history"])
router.include_router(translate.router, tags=["translate"])
