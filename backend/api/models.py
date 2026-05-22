from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
import uuid

class Profile(models.Model):
    user = models.OneOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True, null=True)
    theme_color = models.CharField(max_length=7, default='#ffffff')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    slug = models.SlugField(unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.user.username)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Profile of {self.user.username}"

class Link(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='links')
    title = models.CharField(max_length=255)
    destination_url = models.URLField()
    icon_class = models.CharField(max_length=50, blank=True, null=True) # FontAwesome or Lucide class
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    
    # Personalización avanzada
    color_texto = models.CharField(max_length=7, default='#000000')
    color_fondo = models.CharField(max_length=7, default='#ffffff')
    radio_borde = models.IntegerField(default=8) # en px
    estilo_animacion = models.CharField(max_length=50, blank=True, null=True) # e.g. bounce, pulse
    
    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.title

class Click(models.Model):
    link = models.ForeignKey(Link, on_delete=models.CASCADE, related_name='clicks')
    clicked_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Click on {self.link.title} at {self.clicked_at}"
