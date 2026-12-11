# LinkForge

API REST tipo Linktree hecha con Django y DRF. Cada usuario tiene un perfil público (`/api/u/<slug>/`) con una lista de enlaces personalizables, y una analítica de clics que **no guarda datos personales completos**: la IP se trunca antes de escribirse y los clics se purgan pasado un plazo.

> Alcance: solo backend. No incluye interfaz; la documentación interactiva de la API está en `/api/docs/`.

<details>
<summary>English summary</summary>

Linktree-style REST API built with Django 5.2 and DRF. JWT auth (short-lived access tokens, rotating and blacklisted refresh tokens), per-user link CRUD with URL scheme validation (only `http`/`https`), public profile pages, click redirects with privacy-first analytics (IPv4 truncated to /24, IPv6 to /48, user agent capped at 200 chars, 90-day retention via `purge_clicks`), per-scope rate limiting, OpenAPI schema (drf-spectacular), pytest suite and GitHub Actions CI. Backend only, no UI. See the Spanish sections below for endpoints and setup; the commands are language-neutral.

</details>

## Qué incluye

- Autenticación JWT con `djangorestframework-simplejwt`: acceso de 30 minutos, refresco rotativo con lista negra.
- CRUD de enlaces por usuario, aislado: nadie ve ni toca los enlaces de otro.
- Validación: solo `http` y `https` (se rechazan `javascript:`, `data:`, `file:`, `ftp:`), colores hexadecimales y radio de borde acotado.
- Perfil público sin correo y sin enlaces desactivados.
- Redirección `/api/r/<link_id>/` que cuenta el clic.
- Analítica por enlace (total y serie diaria de 30 días) y resumen del perfil.
- Límite de ritmo: `auth` (registro y login), `redirect`, `anon` y `user`, configurables por entorno.
- Esquema OpenAPI y Swagger UI.

## Endpoints

| Método | Ruta | Descripción | Auth |
|---|---|---|---|
| `POST` | `/api/auth/register/` | Crear usuario y perfil | No |
| `POST` | `/api/auth/login/` | Par access/refresh | No |
| `POST` | `/api/auth/refresh/` | Renovar token (rota el refresh) | No |
| `GET/PATCH` | `/api/profile/me/` | Ver o editar mi perfil | Sí |
| `GET/POST/PATCH/DELETE` | `/api/links/` | CRUD de mis enlaces | Sí |
| `GET` | `/api/links/<id>/analytics/` | Clics del enlace | Sí |
| `GET` | `/api/analytics/summary/` | Total, enlace top y desglose | Sí |
| `GET` | `/api/u/<slug>/` | Perfil público | No |
| `GET` | `/api/r/<link_id>/` | Redirige y registra el clic | No |
| `GET` | `/api/schema/`, `/api/docs/` | OpenAPI y Swagger UI | No |

## Setup local

Requiere Python 3.12 (o 3.10+).

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

export DEBUG=true          # en desarrollo; sin esto SECRET_KEY es obligatorio
python manage.py migrate
python manage.py runserver 8120
```

API en `http://127.0.0.1:8120/api/` y documentación en `http://127.0.0.1:8120/api/docs/`.

Tests y lint:

```bash
ruff check .
pytest
```

## Configuración (variables de entorno)

Plantilla en `backend/.env.example`.

| Variable | Por defecto | Uso |
|---|---|---|
| `SECRET_KEY` | obligatoria si `DEBUG=false` | Clave de Django y de firma JWT |
| `DEBUG` | `false` | Modo desarrollo |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` en debug | Hosts permitidos, separados por coma |
| `CORS_ALLOWED_ORIGINS` | vacío | Orígenes permitidos, separados por coma |
| `TRUST_X_FORWARDED_FOR` | `false` | Solo `true` detrás de un proxy propio |
| `CLICK_RETENTION_DAYS` | `90` | Retención de clics |
| `THROTTLE_AUTH`, `THROTTLE_REDIRECT`, `THROTTLE_ANON`, `THROTTLE_USER` | `10/min`, `120/min`, `60/min`, `300/min` | Límites de ritmo |

## Privacidad y retención

- La IP del visitante se trunca antes de guardarse: IPv4 a `/24` (`203.0.113.77` pasa a `203.0.113.0`) e IPv6 a `/48`. La dirección completa nunca se escribe en la base de datos.
- El `user agent` se recorta a 200 caracteres.
- `X-Forwarded-For` se ignora salvo que actives `TRUST_X_FORWARDED_FOR`, para que nadie falsifique su origen.
- Retención: 90 días por defecto. Programa `python manage.py purge_clicks` (diario, con cron o el planificador de tu plataforma); `--days N` cambia el plazo.
- Si publicas una instancia con visitantes reales, enlaza una política de privacidad que describa lo anterior.

## Producción

`DEBUG=false` activa HTTPS forzoso, HSTS y cookies seguras. En CI se ejecuta `manage.py check --deploy --fail-level ERROR`. Sirve con `gunicorn linkforge.wsgi`, usa Postgres en vez de SQLite y guarda el avatar en un almacenamiento externo.

## Licencia

MIT. Ver [LICENSE](LICENSE).
