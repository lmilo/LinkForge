from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RegisterView, ProfileViewSet, LinkViewSet, 
    PublicProfileView, RedirectView, AnalyticsView
)
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

router = DefaultRouter()
router.register(r'profile', ProfileViewSet, basename='profile')
router.register(r'links', LinkViewSet, basename='links')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('u/<str:slug>/', PublicProfileView.as_view(), name='public_profile'),
    path('r/<int:link_id>/', RedirectView.as_view(), name='redirect'),
    path('analytics/summary/', AnalyticsView.as_view(), name='analytics_summary'),
]
