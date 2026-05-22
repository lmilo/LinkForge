# 🔗 LinkForge

API REST tipo **Linktree / Bento** construida con Django + DRF. Cada usuario tiene un perfil público con un slug único (`/u/<slug>/`) y una lista personalizable de enlaces, con tracking de clicks y analytics básicos.

> Estado: backend en desarrollo. El frontend aún no está implementado.

---

## ✨ Funcionalidades

- 🔐 **Autenticación JWT** (registro, login, refresh) vía `djangorestframework-simplejwt`.
- 👤 **Perfil personalizable** — bio, avatar, color de tema, slug único.
- 🔗 **Enlaces con estilo individual** — color de texto/fondo, radio de borde, animación, ícono.
- 📊 **Tracking de clicks** — registra IP y user-agent en cada redirección.
- 📈 **Analytics** — total de clicks, top link, conteo por enlace.
- 🌐 **Redirección con logging** vía `/r/<link_id>/`.
- 🔓 **Página pública** vía `/u/<slug>/` sin requerir autenticación.

---

## 🛠️ Stack

- **Python 3** + **Django 5.2**
- **Django REST Framework**
- **djangorestframework-simplejwt** — auth JWT (access 1d / refresh 7d)
- **django-cors-headers** — CORS abierto en desarrollo
- **django-cleanup** — borrado automático de archivos al eliminar registros
- **SQLite** (dev) — fácil de migrar a Postgres en producción

---

## 📂 Estructura

```
LinkForge/
└── backend/
    ├── manage.py
    ├── linkforge/             # proyecto Django
    │   ├── settings.py
    │   ├── urls.py
    │   └── wsgi.py / asgi.py
    └── api/                   # app principal
        ├── models.py          # Profile, Link, Click
        ├── serializers.py
        ├── views.py           # Register, ProfileViewSet, LinkViewSet, Public, Redirect, Analytics
        ├── urls.py
        └── migrations/
```

---

## 🗄️ Modelos

| Modelo | Campos relevantes |
|---|---|
| **Profile** | `user` (1:1 User), `bio`, `theme_color`, `avatar`, `slug` (único, auto desde username) |
| **Link** | `profile`, `title`, `destination_url`, `icon_class`, `is_active`, `order`, estilo (`color_texto`, `color_fondo`, `radio_borde`, `estilo_animacion`) |
| **Click** | `link`, `clicked_at`, `ip_address`, `user_agent` |

---

## 🔌 Endpoints

| Método | Ruta | Descripción | Auth |
|---|---|---|---|
| `POST` | `/api/auth/register/` | Crear usuario | ❌ |
| `POST` | `/api/auth/login/` | Obtener par access/refresh | ❌ |
| `POST` | `/api/auth/refresh/` | Refrescar access token | ❌ |
| `GET/PATCH` | `/api/profile/me/` | Ver/editar mi perfil | ✅ |
| `GET/POST/PATCH/DELETE` | `/api/links/` | CRUD de enlaces | ✅ |
| `GET` | `/api/u/<slug>/` | Perfil público | ❌ |
| `GET` | `/api/r/<link_id>/` | Redirige al destino y registra click | ❌ |
| `GET` | `/api/analytics/summary/` | Totales, top link, breakdown por enlace | ✅ |

---

## 🚀 Setup local

### Requisitos
- **Python 3.10+**
- `pip` y `venv`

### Instalación

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install django djangorestframework djangorestframework-simplejwt django-cors-headers django-cleanup pillow

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

API disponible en `http://localhost:8000/api/`.

---

## ⚠️ Notas para producción

Antes de desplegar:
- Cambiar `SECRET_KEY` y leerla de variable de entorno.
- `DEBUG = False` y completar `ALLOWED_HOSTS`.
- Restringir `CORS_ALLOW_ALL_ORIGINS` a dominios concretos.
- Migrar de SQLite a Postgres.
- Servir media/static detrás de un CDN o S3.
- Hay un typo conocido en [backend/api/models.py:7](backend/api/models.py#L7) (`OneOneField` → `OneToOneField`) que debe corregirse antes de hacer migraciones.
