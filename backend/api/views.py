from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from rest_framework import generics, mixins, permissions, views, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Click, Link, Profile
from .privacy import USER_AGENT_MAX, anonymize_ip, client_ip
from .serializers import LinkSerializer, ProfileSerializer, UserSerializer


class AuthThrottledMixin:
    """Límite estricto para registro y login (fuerza bruta)."""
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'


class RegisterView(AuthThrottledMixin, generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = UserSerializer


class LoginView(AuthThrottledMixin, TokenObtainPairView):
    pass


class RefreshView(AuthThrottledMixin, TokenRefreshView):
    pass


class ProfileViewSet(mixins.RetrieveModelMixin, mixins.UpdateModelMixin,
                     viewsets.GenericViewSet):
    """Solo se consulta y edita el perfil propio; se crea al registrarse."""
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Profile.objects.filter(user=self.request.user)

    @action(detail=False, methods=['GET', 'PATCH'])
    def me(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        if request.method == 'GET':
            return Response(self.get_serializer(profile).data)
        serializer = self.get_serializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class LinkViewSet(viewsets.ModelViewSet):
    serializer_class = LinkSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (Link.objects.filter(profile=self.request.user.profile)
                .annotate(click_count=Count('clicks')))

    def perform_create(self, serializer):
        serializer.save(profile=self.request.user.profile)

    @action(detail=True, methods=['GET'], url_path='analytics')
    def analytics(self, request, pk=None):
        """Clics del enlace: total y serie diaria de los últimos 30 días."""
        link = self.get_object()
        since = timezone.now() - timedelta(days=30)
        daily = (link.clicks.filter(clicked_at__gte=since)
                 .values_list('clicked_at__date').annotate(n=Count('id')).order_by('clicked_at__date'))
        return Response({
            'id': link.id,
            'title': link.title,
            'total_clicks': link.clicks.count(),
            'last_30_days': [{'date': d.isoformat(), 'clicks': n} for d, n in daily],
        })


class PublicProfileView(generics.RetrieveAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AnonRateThrottle]
    lookup_field = 'slug'

    def get_queryset(self):
        return Profile.objects.prefetch_related('links')

    def retrieve(self, request, *args, **kwargs):
        data = self.get_serializer(self.get_object()).data
        # La vista pública no expone enlaces desactivados ni el correo.
        data['links'] = [link for link in data['links'] if link['is_active']]
        data.pop('email', None)
        return Response(data)


class RedirectView(views.APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'redirect'
    authentication_classes = []

    def get(self, request, link_id):
        link = get_object_or_404(Link, id=link_id, is_active=True)
        Click.objects.create(
            link=link,
            ip_address=anonymize_ip(client_ip(request, settings.TRUST_X_FORWARDED_FOR)),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:USER_AGENT_MAX],
        )
        return redirect(link.destination_url)


class AnalyticsView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        links = list(Link.objects.filter(profile=request.user.profile)
                     .annotate(clicks_total=Count('clicks')).order_by('-clicks_total', 'id'))
        top = links[0] if links else None
        return Response({
            'total_clicks': sum(link.clicks_total for link in links),
            'top_link': {'id': top.id, 'title': top.title, 'clicks': top.clicks_total} if top else None,
            'links_stats': [{'id': i.id, 'title': i.title, 'clicks': i.clicks_total} for i in links],
        })
