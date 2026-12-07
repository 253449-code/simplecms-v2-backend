# SimpleCMS v2 — Microservicios Backend (`simplecms-v2-backend`)

Monorepo de microservicios de soporte para **SimpleCMS v2**, compuesto por:

- **`metrics-service`**: Servicio independiente de telemetría ligera (`POST /api/v1/events`, `POST /events`) y resumen de métricas agregadas (`GET /api/v1/metrics/summary`).
- **`ssg-page-builder`**: Generador de sitios estáticos (SSG) conectado a `cms-core-api` que compila HTML estático seguro (`cms-landing`, `dev-blog`, `product-landing`), publica hacia GitHub / Vercel Deploy Hooks y registra historial de compilaciones idempotentes.

## Arquitectura de Repositorios

- **API (`simplecms-v2-api`)**: `https://github.com/253449-code/simplecms-v2-api`
- **Backend Microservicios (`simplecms-v2-backend`)**: `https://github.com/253449-code/simplecms-v2-backend`
- **Frontend & Sitios Estáticos (`simplecms-v2-frontend`)**: `https://github.com/253449-code/simplecms-v2-frontend`

## Reglas de Producción

- Contenedores OCI **multi-stage** con usuario no-root y **Gunicorn + Uvicorn workers**.
- Sin `fastapi dev`, `uvicorn --reload` ni SQLite en `ENVIRONMENT=production` (requiere `DATABASE_URL` apuntando a PostgreSQL).
- Documentación OpenAPI / Swagger activa en `/docs` en ambos servicios (`metrics-service` y `ssg-page-builder`).
- CORS estricto configurable mediante `ALLOWED_ORIGINS`.
- Soporte de `Idempotency-Key` en `POST /api/v1/build` de `ssg-page-builder`.

## Enlaces en producción

> *Se actualizarán con las URLs HTTPS en vivo tras completar el despliegue en Neon / Render / Vercel.*

## Ejecución local con Docker Compose

```bash
cp .env.example .env
docker compose up --build
```
