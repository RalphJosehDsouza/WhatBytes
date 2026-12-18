# WhatBytes Healthcare API

Django REST Framework API for a shared doctor directory and private patient records. Uses PostgreSQL 16, Django 5.2 and SimpleJWT. Designed for local assessment with synthetic data.

## Run locally

From the repository root with Docker Desktop running and Python 3 installed, run these commands. Python is only needed on the host to generate the initial secrets.

```sh
python init_env.py
docker compose up --build -d
docker compose logs api
```

On Windows, if Python is unavailable on PATH, use `"%LOCALAPPDATA%\Programs\Python\Python312\python.exe" init_env.py` in CMD. Alternatively, copy .env.example to .env and fill both empty values with separate random strings of at least 32 characters.

The API starts at http://127.0.0.1:8000/api/ after database health checks and migrations. There is no homepage. Use an API client with JSON requests. Stop with `docker compose down`. The database stays in a named volume. Keep .env private and retain the original database credentials when reusing this volume.

## Explore the API

- Open [Swagger UI](http://127.0.0.1:8000/api/docs/) after starting Compose. Expand **Register account**, choose **Try it out**, replace the example fields and execute. Log in with the same email and password. Paste only the access token into **Authorize** and try the protected routes.
- Download the [OpenAPI schema](http://127.0.0.1:8000/api/schema/) or inspect [openapi.json](config/openapi.json). Docker bundles the Swagger assets during the image build.
- Import [WhatBytes.postman_collection.json](docs/WhatBytes.postman_collection.json) into Postman. Use **Run collection** in the default order with one iteration. The collection uses the local server by default. It generates a unique demo login, captures tokens and IDs for this run, checks response codes and removes the assignment, patient and doctor. Each run leaves one test user because the API has no account deletion route. Use a development database.

## Data model

```mermaid
erDiagram
    USER ||--o{ PATIENT : creates
    USER ||--o{ DOCTOR : creates
    PATIENT ||--o{ MAPPING : has
    DOCTOR ||--o{ MAPPING : has
    USER {
        bigint id PK
        string name
        string email UK
        string password "Django password hash"
    }
    PATIENT {
        bigint id PK
        bigint created_by_id FK
        string name
        date date_of_birth
    }
    DOCTOR {
        bigint id PK
        bigint created_by_id FK
        string name
        string specialization
        string email UK
    }
    MAPPING {
        bigint id PK
        bigint patient_id FK
        bigint doctor_id FK
    }
```

The database enforces uniqueness on the patient and doctor pair. A mapping inherits its access rules from its patient. The diagram omits Django's internal permissions and administrative fields.

## Test with PostgreSQL

```sh
docker compose run --rm api python manage.py makemigrations --check --dry-run
docker compose run --rm api python manage.py test -v 2
```

The DRF client tests use a separate test database. They cover authentication, password hashing, validation, CRUD, assignment removal, cascading deletion and isolation between two accounts. GitHub Actions runs the checks on pushes and pull requests. Rebuild the API image after source changes.

## Try it in Postman

Set the base URL to `http://127.0.0.1:8000/api`. Send these JSON bodies using POST in order. Use the returned IDs in place of the sample values.

| Path | JSON body |
| --- | --- |
| /auth/register/ | `{"name":"Sam Lee","email":"sam@example.org","password":"Example-Rain!4928"}` |
| /auth/login/ | `{"email":"sam@example.org","password":"Example-Rain!4928"}` |
| /patients/ | `{"name":"Alex Roy","date_of_birth":"1998-06-14"}` |
| /doctors/ | `{"name":"Dr Patel","specialization":"Cardiology","email":"patel@example.org"}` |
| /mappings/ | `{"patient":1,"doctor":1}` |

After login, select **Authorization → Bearer Token** and paste the access token for all record requests. The access token lasts 15 minutes. POST `{"refresh":"<refresh token>"}` to `/auth/refresh/` for a fresh access token within one day. Registration returns the user ID, name and normalized email. The password is never returned.

## Routes

All paths below include the /api prefix and require a valid access token.

| Path | Methods | Access and response |
| --- | --- | --- |
| /api/patients/ | GET, POST | List your patients or create one |
| /api/patients/{id}/ | GET, PUT, PATCH, DELETE | Read, replace, partially update or delete your patient |
| /api/doctors/ | GET, POST | List all doctors or add one |
| /api/doctors/{id}/ | GET, PUT, PATCH, DELETE | Anyone signed in can read. Only the creator can change or delete |
| /api/mappings/ | GET, POST | List assignments for your patients or assign any existing doctor |
| /api/mappings/{patient_id}/ | GET | List doctor objects for one of your patients |
| /api/mappings/{mapping_id}/ | DELETE | Remove a single assignment using its own ID |

For example, assigning doctor 3 to patient 8 might return `{"id":12,"patient":8,"doctor":3}`. GET `/api/mappings/8/` lists that patient's doctors. DELETE `/api/mappings/12/` removes only that link. Deleting a doctor or patient removes its assignments.

PUT requires the full creation body. PATCH accepts changed fields. Successful creates return 201, reads and updates return 200, and deletes return 204. Invalid fields, duplicate emails within a record type and duplicate assignments return 400. Missing or invalid credentials return 401. Editing another user's doctor returns 403. Private records belonging to another user return 404 on detail routes.

## Scope

This is a development setup. It uses the Django development server, a local database administrator role for test database creation and a loopback-only HTTP port. Before handling real patient information, review access policies, audit logging, retention, encryption, backups, least-privilege database roles and deployment security.
