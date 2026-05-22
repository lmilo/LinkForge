from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Profile, Link, Click

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password']
        
    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password']
        )
        # Profile is created automatically via signal or manually here
        Profile.objects.get_or_create(user=user)
        return user

class LinkSerializer(serializers.ModelSerializer):
    click_count = serializers.IntegerField(source='clicks.count', read_only=True)
    
    class Meta:
        model = Link
        fields = [
            'id', 'profile', 'title', 'destination_url', 'icon_class', 
            'is_active', 'order', 'color_texto', 'color_fondo', 
            'radio_borde', 'estilo_animacion', 'click_count'
        ]
        read_only_fields = ['profile']

class ProfileSerializer(serializers.ModelSerializer):
    links = LinkSerializer(many=True, read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    
    class Meta:
        model = Profile
        fields = ['id', 'username', 'email', 'bio', 'theme_color', 'avatar', 'slug', 'links']
        read_only_fields = ['slug', 'username', 'email']

class ClickSerializer(serializers.ModelSerializer):
    class Meta:
        model = Click
        fields = ['id', 'link', 'clicked_at', 'ip_address', 'user_agent']
        read_only_fields = ['clicked_at']
