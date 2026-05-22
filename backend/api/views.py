from django.shortcuts import get_object_or_404, redirect
from rest_framework import viewsets, permissions, generics, status, views
from rest_framework.response import Response
from rest_framework.decorators import action
from django.contrib.auth.models import User
from .models import Profile, Link, Click
from .serializers import UserSerializer, ProfileSerializer, LinkSerializer, ClickSerializer
from rest_framework_simplejwt.views import TokenObtainPairView

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = UserSerializer

class ProfileViewSet(viewsets.ModelViewSet):
    queryset = Profile.objects.all()
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Profile.objects.filter(user=self.request.user)

    @action(detail=False, methods=['GET', 'PATCH'])
    def me(self, request):
        profile = request.user.profile
        if request.method == 'GET':
            serializer = self.get_serializer(profile)
            return Response(serializer.data)
        elif request.method == 'PATCH':
            serializer = self.get_serializer(profile, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)

class LinkViewSet(viewsets.ModelViewSet):
    serializer_class = LinkSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Link.objects.filter(profile=self.request.user.profile)

    def perform_create(self, serializer):
        serializer.save(profile=self.request.user.profile)

class PublicProfileView(generics.RetrieveAPIView):
    queryset = Profile.objects.all()
    serializer_class = ProfileSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'slug'

class RedirectView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, link_id):
        link = get_object_or_404(Link, id=link_id, is_active=True)
        # Log click
        Click.objects.create(
            link=link,
            ip_address=self.get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        return redirect(link.destination_url)

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip

class AnalyticsView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        profile = request.user.profile
        links = Link.objects.filter(profile=profile)
        
        total_clicks = sum([link.clicks.count() for link in links])
        
        top_link = None
        max_clicks = -1
        for link in links:
            count = link.clicks.count()
            if count > max_clicks:
                max_clicks = count
                top_link = link
        
        data = {
            'total_clicks': total_clicks,
            'top_link': {
                'id': top_link.id,
                'title': top_link.title,
                'clicks': max_clicks
            } if top_link else None,
            'links_stats': [
                {
                    'id': link.id,
                    'title': link.title,
                    'clicks': link.clicks.count()
                } for link in links
            ]
        }
        return Response(data)
