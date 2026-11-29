from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AnydeskStationViewSet, QuickAnydeskHistoryViewSet

router = DefaultRouter()
router.register('quick-history', QuickAnydeskHistoryViewSet, basename='quick-anydesk-history')
router.register('', AnydeskStationViewSet, basename='anydesk')

urlpatterns = [
    path('', include(router.urls)),
]
