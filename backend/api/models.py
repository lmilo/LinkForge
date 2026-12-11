from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils.text import slugify

hex_color = RegexValidator(r'^#[0-9a-fA-F]{6}$', 'Usa un color hexadecimal como #1a2b3c.')

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True, null=True)
    theme_color = models.CharField(max_length=7, default='#ffffff', validators=[hex_color])
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    slug = models.SlugField(unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.user.username) or 'user'
            slug, n = base, 2
            while Profile.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f'{base}-{n}', n + 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Profile of {self.user.username}"

class Link(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='links')
    title = models.CharField(max_length=255)
    destination_url = models.URLField(max_length=2048)
    icon_class = models.CharField(max_length=50, blank=True, null=True) # FontAwesome or Lucide class
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    
    # Personalización avanzada
    color_texto = models.CharField(max_length=7, default='#000000', validators=[hex_color])
    color_fondo = models.CharField(max_length=7, default='#ffffff', validators=[hex_color])
    radio_borde = models.IntegerField(
        default=8, validators=[MinValueValidator(0), MaxValueValidator(64)])  # px
    estilo_animacion = models.CharField(max_length=50, blank=True, null=True) # e.g. bounce, pulse
    
    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.title

class Click(models.Model):
    link = models.ForeignKey(Link, on_delete=models.CASCADE, related_name='clicks')
    clicked_at = models.DateTimeField(auto_now_add=True)
    # IP truncada (/24 IPv4, /48 IPv6); nunca se guarda la dirección completa.
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.CharField(max_length=200, blank=True, default='')

    def __str__(self):
        return f"Click on {self.link.title} at {self.clicked_at}"
