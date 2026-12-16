# Videoflix

Videoflix is a Django REST API for a video-on-demand application. It provides account registration, a protected video catalog, and HTTP Live Streaming (HLS) playback. Administrators upload videos through Django Admin. A Redis Queue (RQ) worker uses FFmpeg to generate HLS playlists and segments in 480p, 720p, and 1080p.

## Features

- Account registration with email activation and password reset
- JWT login with HttpOnly access and refresh cookies
- Token refresh and logout with refresh-token blacklisting
- Authenticated video catalog with thumbnails and categories
- Video uploads through Django Admin
- Background HLS transcoding and authenticated playlist and segment delivery

## Tech Stack

| Component | Purpose |
| --- | --- |
| Django, Django REST Framework, Simple JWT | API, admin interface, and authentication |
| PostgreSQL | User accounts and video metadata |
| Redis and Django RQ | Background job queue |
| FFmpeg | HLS transcoding |
| Gunicorn and Nginx | Application server and reverse proxy |
| Docker Compose | Local development environment |

## Getting Started

### Prerequisites

- Docker with Docker Compose
- The supplied Videoflix frontend, served locally on port 5500

### Start the Backend

From the backend project directory, create a local environment file:

```bash
cp -n .env.template .env
```

Set `SECRET_KEY`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` in `.env`. For local browser access, add these values:

```dotenv
ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:5500,http://localhost:5500
```

Check that Django’s `CORS_ALLOWED_ORIGINS` includes `http://127.0.0.1:5500` and that `CORS_ALLOW_CREDENTIALS` is enabled. Then start the services and prepare the database:

```bash
docker compose up -d --build
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py createsuperuser
```

### Run the Frontend

Serve the supplied frontend on port 5500 using its setup instructions. Open [the frontend](http://127.0.0.1:5500/) using `127.0.0.1` to match its configured API host. The API is available at [http://127.0.0.1:8000/api/](http://127.0.0.1:8000/api/).

## Usage

1. Register an account through the frontend. The local email backend prints activation and password reset messages to the backend logs. Run `docker compose logs --tail=100 backend` to retrieve the activation link.
2. Open the activation link, then sign in through the frontend.
3. Sign in to [Django Admin](http://127.0.0.1:8000/admin/) with the superuser account. Upload a video and add a title, description, thumbnail, and category.
4. Check the backend logs for the transcoding job. HLS output is stored in `hls/<video_id>/<resolution>/`. Once processing finishes, open the video in the frontend and select a resolution.

For password resets through the browser, set `PASSWORD_RESET_URL` to the reset page provided by the frontend and keep the `{uid}` and `{token}` placeholders.

## API Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/register/` | Create an inactive account and generate an activation email |
| GET | `/api/activate/<uidb64>/<token>/` | Activate an account |
| POST | `/api/login/` | Set the access and refresh cookies |
| POST | `/api/token/refresh/` | Renew the access cookie using the refresh cookie |
| POST | `/api/logout/` | Blacklist the refresh token and clear both cookies |
| POST | `/api/password_reset/` | Request a password reset link |
| POST | `/api/password_confirm/<uidb64>/<token>/` | Set a new password |
| GET | `/api/video/` | List video metadata |
| GET | `/api/video/<movie_id>/<resolution>/index.m3u8` | Return the HLS playlist for a resolution |
| GET | `/api/video/<movie_id>/<resolution>/<segment>/` | Return an MPEG-TS segment |

The video endpoints require a valid `access_token` cookie. HLS segment URLs also work without a trailing slash so the player can request the relative paths written by FFmpeg.

## Development Checks

```bash
docker compose ps
docker compose exec backend python manage.py check
docker compose logs -f backend
```

To verify transcoding for a particular video, replace `1` with its ID:

```bash
docker compose exec -T backend find /app/hls/1 -name index.m3u8
```