
# ThinxFresh Device Management API

## 1. Project Overview

A standalone REST API for managing synthetic IoT devices used in cold chain monitoring systems.

The application supports device registration, retrieval, searching, filtering, pagination, full updates, partial updates and soft deletion.

All device records are stored in PostgreSQL with API-level validation and database-level constraints.

## 2. Technology Stack

- Python
- Django
- Django REST Framework
- PostgreSQL
- Psycopg
- Django ORM
- Postman
- Swagger/OpenAPI
- Git

## 3. Installation and Setup

### Create a virtual environment

```powershell
python -m venv venv
```

### Activate the virtual environment

```powershell
.\venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
pip install -r requirements.txt
```

## 4. PostgreSQL Database Setup

Install PostgreSQL and ensure the database server is running.

Connect to PostgreSQL using an administrator account and execute:

```sql
CREATE USER thinxfresh_user WITH LOGIN CREATEDB
PASSWORD 'your_secure_password';

CREATE DATABASE thinxfresh_assignment
OWNER thinxfresh_user;
```

The CREATEDB permission allows Django to create a separate database for automated integration testing.

Skip this step if the database and user already exist.

## 5. Environment Configuration

Create a .env file in the project root using .env.example as a reference.

```env
DB_NAME=thinxfresh_assignment
DB_USER=thinxfresh_user
DB_PASSWORD=your_secure_password
DB_HOST=localhost
DB_PORT=5432
```

Do not commit actual database credentials to Git.

## 6. Database Migrations

```powershell
python manage.py migrate
```

The migrations create the database tables, constraints and indexes.

## 7. Seed Mock Data

```powershell
python manage.py seed_devices
```

The seed command creates five synthetic device records.

The command is idempotent and does not create duplicate records or restore soft-deleted devices.

## 8. Start the Application

```powershell
python manage.py runserver
```

Base URL:

http://127.0.0.1:8000/

## 9. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/v1/devices/ | Register a device |
| GET | /api/v1/devices/ | List devices |
| GET | /api/v1/devices/{id}/ | Retrieve a device |
| PUT | /api/v1/devices/{id}/ | Full update |
| PATCH | /api/v1/devices/{id}/ | Partial update |
| DELETE | /api/v1/devices/{id}/ | Soft delete |

The id in the URL represents the UUID primary key, not the business device_id.

## 10. Validation and Data Integrity

- All 30 client-supplied fields are required during registration.
- UUID primary keys are generated automatically.
- Device ID, serial number, IMEI and ICCID are unique.
- Device ID, serial number and IMEI are immutable.
- Invalid JSON types and unknown fields are rejected.
- IMEI values must satisfy the Luhn checksum.
- Numeric values must satisfy their specified ranges.
- Email, phone number, dates and version formats are validated.
- Upload intervals must be exact multiples of sampling intervals.
- Charging requires an external power source.
- Partial updates validate the merged device state.
- Database constraints provide additional integrity protection.

## 11. Searching and Filtering

Supported query parameters:

- search
- device_type
- device_status
- is_online
- is_charging
- movement_status
- location_type
- battery_min
- battery_max
- temperature_min
- temperature_max
- reported_from
- reported_to
- ordering
- page
- page_size

Example:

```http
GET /api/v1/devices/?device_type=TF6&is_online=true&battery_max=20&ordering=-battery_percentage&page=1&page_size=10
```

Default page size: 10.

Maximum page size: 100.

## 12. HTTP Status Codes

| Status | Description |
|---|---|
| 200 | Successful retrieval or update |
| 201 | Device registered successfully |
| 204 | Device soft-deleted successfully |
| 400 | Validation failure |
| 404 | Device not found |
| 405 | Method not allowed |
| 409 | Duplicate identifier or deletion conflict |
| 415 | Unsupported media type |
| 500 | Internal server error |

## 13. Soft Deletion

DELETE does not physically remove the database record.

Instead, it updates:

- is_deleted
- deleted_at
- updated_at

Soft-deleted devices are excluded from normal API responses.

Devices with IN_TRIP status cannot be deleted.

Identifiers belonging to deleted devices cannot be reused.

Verify soft deletion directly in PostgreSQL:

```sql
SELECT id, device_id, is_deleted, deleted_at, updated_at
FROM devices
WHERE is_deleted = TRUE;
```

## 14. Automated Integration Tests

Execute:

```powershell
python manage.py test devices.test_assessment -v 2
```

The test suite covers:

- Device registration and retrieval
- Required fields and input validation
- Numeric boundary values
- Duplicate identifiers
- Cross-field validation
- Full and partial updates
- Filtering and pagination
- Soft deletion
- PostgreSQL database constraints
- Invalid HTTP requests

Django creates a separate PostgreSQL test database.

## 15. Swagger/OpenAPI Documentation

Swagger UI:

http://127.0.0.1:8000/api/docs/

OpenAPI schema:

http://127.0.0.1:8000/api/schema/

Generate and validate the schema:

```powershell
python manage.py spectacular --file schema.yaml --validate
```

## 16. Postman Testing

Import the submitted Postman collection into Postman.

Start the Django development server before executing requests.

The collection includes positive and negative API scenarios.

## 17. Database Design

Database: thinxfresh_assignment

Business table: devices

Total columns: 35

The database ER diagram is available at:

[Database ER Diagram](docs/database-erd.md)

## 18. Project Scope

This application is intended for local development and assessment purposes.

All device identifiers and records are synthetic.

Authentication, authorization, frontend development,
physical device integration and cloud deployment
are outside the assessment scope.
