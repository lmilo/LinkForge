from datetime import timedelta

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.throttling import SimpleRateThrottle

from api.models import Click, Link, Profile
from api.privacy import anonymize_ip

pytestmark = pytest.mark.django_db
TEST_PW = '-'.join(['Prueba', 'larga', 'segura', '9183'])


RATES = {'anon': '1000/min', 'user': '1000/min', 'auth': '1000/min', 'redirect': '1000/min'}


@pytest.fixture(autouse=True)
def _no_throttle(monkeypatch):
    # DRF lee las tasas al importar, por eso se parchea la clase y no settings.
    monkeypatch.setattr(SimpleRateThrottle, 'THROTTLE_RATES', dict(RATES))
    cache.clear()


def register(client, username='ana', email='ana@example.com', password=TEST_PW):
    return client.post('/api/auth/register/', {'username': username, 'email': email, 'password': password})


def auth_client(username='ana'):
    c = APIClient()
    register(c, username, f'{username}@example.com')
    token = c.post('/api/auth/login/', {'username': username, 'password': TEST_PW}).data['access']
    c.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
    return c


def make_link(c, **extra):
    data = {'title': 'Mi sitio', 'destination_url': 'https://example.com/a', **extra}
    return c.post('/api/links/', data)


# ---- autenticación ----
def test_register_creates_profile_and_unique_slug():
    c = APIClient()
    assert register(c, 'a.b').status_code == 201
    assert register(c, 'ab', 'x@example.com').status_code == 201
    slugs = set(Profile.objects.values_list('slug', flat=True))
    assert slugs == {'ab', 'ab-2'}


def test_register_rejects_weak_password_and_duplicates():
    c = APIClient()
    assert register(c, password='123').status_code == 400
    assert register(c).status_code == 201
    assert register(c).status_code == 400


def test_api_requires_auth():
    c = APIClient()
    for url in ('/api/links/', '/api/profile/me/', '/api/analytics/summary/'):
        assert c.get(url).status_code == 401


def test_login_wrong_password():
    c = APIClient()
    register(c)
    assert c.post('/api/auth/login/', {'username': 'ana', 'password': 'nope'}).status_code == 401


# ---- enlaces ----
def test_create_link_and_validations():
    c = auth_client()
    assert make_link(c).status_code == 201
    assert make_link(c, destination_url='no es url').status_code == 400
    for bad in ('javascript:alert(1)', 'data:text/html,hi', 'ftp://example.com/f', 'file:///etc/passwd'):
        assert make_link(c, destination_url=bad).status_code == 400, bad
    assert make_link(c, color_texto='rojo').status_code == 400
    assert make_link(c, radio_borde=500).status_code == 400


def test_users_cannot_touch_other_links():
    a, b = auth_client('ana'), auth_client('beto')
    link_id = make_link(a).data['id']
    assert b.get(f'/api/links/{link_id}/').status_code == 404
    assert b.delete(f'/api/links/{link_id}/').status_code == 404
    assert b.get(f'/api/links/{link_id}/analytics/').status_code == 404
    assert Link.objects.filter(id=link_id).exists()


def test_profile_cannot_be_created_or_deleted_via_api():
    c = auth_client()
    assert c.post('/api/profile/', {}).status_code in (404, 405)
    pk = Profile.objects.get().pk
    assert c.delete(f'/api/profile/{pk}/').status_code == 405


# ---- redirección y analítica ----
def test_redirect_counts_clicks_and_anonymizes():
    c = auth_client()
    link_id = make_link(c).data['id']
    anon = APIClient()
    r = anon.get(f'/api/r/{link_id}/', REMOTE_ADDR='203.0.113.77', HTTP_USER_AGENT='x' * 500)
    assert r.status_code == 302 and r['Location'] == 'https://example.com/a'
    click = Click.objects.get()
    assert click.ip_address == '203.0.113.0'
    assert len(click.user_agent) == 200
    assert c.get('/api/analytics/summary/').data['total_clicks'] == 1


def test_forwarded_header_ignored_unless_trusted(settings):
    c = auth_client()
    link_id = make_link(c).data['id']
    APIClient().get(f'/api/r/{link_id}/', REMOTE_ADDR='198.51.100.9', HTTP_X_FORWARDED_FOR='6.6.6.6')
    assert Click.objects.get().ip_address == '198.51.100.0'
    settings.TRUST_X_FORWARDED_FOR = True
    APIClient().get(f'/api/r/{link_id}/', REMOTE_ADDR='10.0.0.1',
                    HTTP_X_FORWARDED_FOR='6.6.6.6, 198.51.100.9')
    assert Click.objects.latest('id').ip_address == '198.51.100.0'


def test_inactive_or_missing_link_404():
    c = auth_client()
    link_id = make_link(c, is_active=False).data['id']
    assert APIClient().get(f'/api/r/{link_id}/').status_code == 404
    assert APIClient().get('/api/r/99999/').status_code == 404


def test_link_analytics_and_summary():
    c = auth_client()
    first, second = make_link(c).data['id'], make_link(c, title='Otro').data['id']
    for _ in range(3):
        APIClient().get(f'/api/r/{first}/')
    APIClient().get(f'/api/r/{second}/')
    data = c.get(f'/api/links/{first}/analytics/').data
    assert data['total_clicks'] == 3 and data['last_30_days'][0]['clicks'] == 3
    summary = c.get('/api/analytics/summary/').data
    assert summary['total_clicks'] == 4 and summary['top_link']['id'] == first
    assert c.get('/api/links/').data[0]['click_count'] == 3


def test_public_profile_hides_inactive_links_and_email():
    c = auth_client()
    make_link(c)
    make_link(c, title='Oculto', is_active=False)
    data = APIClient().get('/api/u/ana/').data
    assert [item['title'] for item in data['links']] == ['Mi sitio']
    assert 'email' not in data


# ---- privacidad y límites ----
@pytest.mark.parametrize('raw,expected', [
    ('203.0.113.77', '203.0.113.0'),
    ('2001:db8:1234:5678::1', '2001:db8:1234::'),
    ('::ffff:198.51.100.9', '198.51.100.0'),
    ('basura', None), ('', None), (None, None),
])
def test_anonymize_ip(raw, expected):
    assert anonymize_ip(raw) == expected


def test_purge_clicks_removes_only_old():
    c = auth_client()
    link = Link.objects.get(id=make_link(c).data['id'])
    old, new = Click.objects.create(link=link), Click.objects.create(link=link)
    Click.objects.filter(pk=old.pk).update(clicked_at=timezone.now() - timedelta(days=120))
    call_command('purge_clicks', days=90)
    assert list(Click.objects.values_list('pk', flat=True)) == [new.pk]


def test_login_is_rate_limited(monkeypatch):
    monkeypatch.setattr(SimpleRateThrottle, 'THROTTLE_RATES', {**RATES, 'auth': '3/min'})
    c = APIClient()
    codes = [c.post('/api/auth/login/', {'username': 'x', 'password': 'y'}).status_code for _ in range(5)]
    assert codes[:3] == [401] * 3 and codes[3:] == [429, 429]


def test_openapi_schema_served():
    r = APIClient().get('/api/schema/')
    assert r.status_code == 200
