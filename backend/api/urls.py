from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from .views import (
    AnalyticsView,
    LinkViewSet,
    LoginView,
    ProfileViewSet,
    PublicProfileView,
    RedirectView,
    RefreshView,
    RegisterView,
)

router = DefaultRouter()
router.register(r'profile', ProfileViewSet, basename='profile')
router.register(r'links', LinkViewSet, basename='links')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', LoginView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', RefreshView.as_view(), name='token_refresh'),
    path('u/<str:slug>/', PublicProfileView.as_view(), name='public_profile'),
    path('r/<int:link_id>/', RedirectView.as_view(), name='redirect'),
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='docs'),
    path('analytics/summary/', AnalyticsView.as_view(), name='analytics_summary'),
]
