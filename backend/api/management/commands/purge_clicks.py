from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from api.models import Click


class Command(BaseCommand):
    help = 'Borra clics más viejos que la retención (CLICK_RETENTION_DAYS por defecto).'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=settings.CLICK_RETENTION_DAYS)

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(days=options['days'])
        deleted, _ = Click.objects.filter(clicked_at__lt=cutoff).delete()
        self.stdout.write(f'{deleted} clics eliminados (anteriores a {cutoff:%Y-%m-%d}).')
