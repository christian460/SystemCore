# Arquitectura Implementada — SystemCore

## 1. Visión General
SystemCore utiliza una **arquitectura híbrida modular**:
- **Frontend (`frontend/frontend_syco`)**: Next.js 16 + React 19 + TypeScript (App Router), organizado por funcionalidades (`features/*`) con MVVM ligero en vistas con estado, páginas públicas estáticas (`app/(public)`), rutas privadas protegidas (`app/(intranet)` + `proxy.ts`) y Route Handlers BFF (`app/api/auth/*`) para gestionar tokens JWT en cookies `HttpOnly`.
- **Backend (`backend/Bakend_SyCo`)**: Monolito modular en Django 6 + DRF, organizado por dominios (`apps/common`, `apps/accounts`) con separación interna por capas (`models`, `selectors`, `services`, `permissions`, `api/serializers`, `api/views`, `api/urls`).
- **Infraestructura (`docker-compose.yml`)**: Contenedores orquestados tras Nginx como proxy inverso y PostgreSQL 16.

## 2. Diagrama de Arquitectura
```mermaid
flowchart TB
    Browser["Navegador Web"] --> Nginx["Nginx Proxy Inverso"]
    Nginx -->|"PUBLIC_DOMAIN / APP_DOMAIN"| Frontend["Next.js 16 (App Router + BFF HttpOnly)"]
    Nginx -->|"API_DOMAIN"| Backend["Django 6 + DRF (Gunicorn)"]

    Frontend -->|"INTERNAL_API_URL (REST/JSON)"| Backend
    Backend -->|"systemcore_user"| PG_Sys[("PostgreSQL: systemcore_db")]
```

## 3. Evolución Modular en Backend
Actualmente se mantienen únicamente los módulos con funcionalidad real implementada:
- `apps/common`: permisos basados en rol (`EsAdmin`, `EsGestor`, `EsUsuarioActivo`), paginación estándar y `/api/health/`.
- `apps/accounts` (`label='Core'` para compatibilidad no destructiva con `AUTH_USER_MODEL='Core.Usuario'`): autenticación JWT, perfil y gestión administrativa de usuarios.

Cuando se implementen los nuevos dominios de negocio (`employees`, `products`, `sectors`, `administration`) o futuras integraciones externas (como Moodle), deben incorporarse como nuevas apps bajo `backend/Bakend_SyCo/apps/` manteniendo la misma separación interna y sin acoplar bases de datos de servicios externos.
