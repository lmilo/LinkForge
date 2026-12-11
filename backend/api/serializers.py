from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Click, Link, Profile


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password']

    def validate(self, attrs):
        candidate = User(username=attrs.get('username', ''), email=attrs.get('email', ''))
        try:
            validate_password(attrs['password'], candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password': list(exc.messages)}) from exc
        return attrs
        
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
    click_count = serializers.IntegerField(read_only=True, default=0)
    
    ALLOWED_SCHEMES = ('http', 'https')

    def validate_destination_url(self, value):
        scheme = value.split(':', 1)[0].lower()
        if scheme not in self.ALLOWED_SCHEMES:
            raise serializers.ValidationError('Solo se permiten URLs http o https.')
        return value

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
        read_only_fields = fields
