# Ipak Backend

A Django REST Framework backend powering the Ipak platform, providing account management, shop management, product catalogs, ratings, comments, and API functionality.

## Overview

Ipak Backend is a RESTful API built with Django and Django REST Framework. It provides the backend infrastructure for a platform connecting shops and their products through a structured API.

The project includes account authentication, shop and product management, geographical location support, image storage, and API documentation.

## Features

### Account Management
- User registration and email verification
- JWT-based authentication
- Login and logout
- Access token refresh
- Account profile retrieval
- Password change and recovery

### Shop Management
- Create and retrieve shops
- Shop ownership management
- Shop contact information
- Opening hours and geographical locations
- Shop ratings and comments

### Product Management
- Product catalog management
- Product categories and brands
- Manufacturer country information
- Product sizes and colors
- Gender classification
- Product image management
- Product availability tracking

### API Documentation
- OpenAPI schema generation
- Interactive Swagger UI
- Standardized API error handling

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Programming language |
| Django | Backend framework |
| Django REST Framework | REST API |
| PostgreSQL | Relational database |
| PostGIS | Geographical data |
| Redis | Caching |
| Cloudinary | Media storage |
| Simple JWT | Authentication |
| drf-spectacular | API documentation |
| WhiteNoise | Static file serving |
| Vercel | Deployment configuration |

## Project Structure

```text
Ipak/
├── apps/
│   ├── accounts/       # Account management and authentication
│   ├── shops/          # Shops, products, ratings and comments
│   └── api/            # API routing and documentation
│
├── core/
│   ├── settings.py     # Django configuration
│   ├── urls.py         # Root URL configuration
│   ├── wsgi.py         # WSGI application
│   └── asgi.py         # ASGI application
│
├── .gitignore
├── manage.py
├── requirements.txt
└── vercel.json
```

## Getting Started

### Prerequisites

Make sure you have installed:

- Python
- PostgreSQL with PostGIS
- Redis
- GDAL and GEOS system libraries

A Cloudinary account is also required for configured media storage.

### 1. Clone the repository

```bash
git clone https://github.com/IpakBackend/Ipak.git
cd Ipak
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows**

```bash
.venv\Scripts\activate
```

**Linux / macOS**

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

Configure the following variables:

```env
SECRET_KEY=your-django-secret-key
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=your_database
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_HOST=localhost
DB_PORT=5432

REDIS_URL=redis://localhost:6379/0

CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_cloudinary_api_key
CLOUDINARY_API_SECRET=your_cloudinary_api_secret

TURNSTILE_SECRET_KEY=your_turnstile_secret_key

FRONTEND_URL=http://localhost:3000

PROJ_LIBRARY_PATH=libproj.so
GDAL_LIBRARY_PATH=libgdal.so
GEOS_LIBRARY_PATH=libgeos_c.so.1
```

Adjust system library paths according to your operating system.

Never commit real credentials or production secrets.

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Create an administrator account

```bash
python manage.py createsuperuser
```

### 7. Start the development server

```bash
python manage.py runserver
```

The API will be available at:

```text
http://127.0.0.1:8000/api/
```

## API Documentation

Once the server is running, access:

| Resource | Endpoint |
|---|---|
| API root | `/api/` |
| OpenAPI schema | `/api/schema/` |
| Swagger UI | `/api/docs/` |
| Account endpoints | `/api/auth/accounts/` |
| Shop endpoints | `/api/shops/` |
| Color endpoints | `/api/colors/` |

## Deployment

The repository includes a Vercel deployment configuration.

Production deployment requires the appropriate environment variables, database connectivity, Redis connectivity, media storage configuration, and compatible geographical system libraries.

See `vercel.json` and Django's deployment documentation before deploying.

## Contributing

This repository is publicly available for inspection and project evaluation.

Please contact the copyright holder before proposing or distributing changes intended for reuse.

## License

Copyright © 2026 Shohjahon Oktamov. All rights reserved.

This project is proprietary. See [LICENSE](LICENSE) for details.

See [LICENSE](LICENSE) for details.
