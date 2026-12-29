# Multi-User Task Management Backend

A containerized REST API built with FastAPI and PostgreSQL, featuring JWT authentication, user-specific task management, advanced querying, database migrations, and automated testing.

## Features

- User registration and login
- JWT-based authentication with token expiration
- Secure password hashing
- User-specific task ownership and authorization
- Complete CRUD operations
- Pagination, filtering, searching, and sorting
- Standardized error responses
- PostgreSQL persistence using SQLAlchemy ORM
- Database migrations using Alembic
- Composite database indexing
- Automated API and integration tests
- Docker-based deployment
- Container health checks
- Interactive Swagger documentation

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API framework |
| PostgreSQL | Relational database |
| SQLAlchemy | Object-relational mapping |
| Alembic | Database migrations |
| Pydantic | Request and response validation |
| PyJWT | Authentication tokens |
| pwdlib | Password hashing |
| Pytest | Automated testing |
| Docker | Containerization |
| Docker Compose | Multi-container orchestration |
| Uvicorn | ASGI server |

## Architecture

```text
Client
  |
  v
FastAPI Application
  |
  +-- Authentication and Authorization
  |
  +-- Request Validation
  |
  +-- API Routers
  |
  +-- Exception Handlers
  |
  v
SQLAlchemy ORM
  |
  v
PostgreSQL
```

## Project Structure

```text
task-management-backend/
├── routers/
│   ├── auth.py
│   └── tasks.py
├── alembic/
├── main.py
├── database.py
├── models.py
├── schemas.py
├── security.py
├── dependencies.py
├── exceptions.py
├── test_main.py
├── alembic.ini
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
├── .env.example
└── README.md
```

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | /auth/register | Register a user |
| POST | /auth/login | Obtain an access token |
| GET | /auth/me | Retrieve authenticated user |

### Task Management

All task endpoints require authentication.

| Method | Endpoint | Description |
|---|---|---|
| POST | /tasks | Create a task |
| GET | /tasks | List owned tasks |
| GET | /tasks/{id} | Retrieve a task |
| PATCH | /tasks/{id} | Update a task |
| DELETE | /tasks/{id} | Delete a task |

### System

| Method | Endpoint | Description |
|---|---|---|
| GET | / | API welcome message |
| GET | /health | Application health check |
| GET | /docs | Interactive API documentation |

## Advanced Querying

The task listing endpoint supports:

| Parameter | Description |
|---|---|
| limit | Maximum number of results |
| offset | Number of records to skip |
| completed | Filter by completion status |
| search | Search titles and descriptions |
| sort_by | Sort by ID, title, or completion status |
| sort_order | Ascending or descending order |

Example:

```http
GET /tasks?limit=10&offset=0&completed=false&sort_by=title&sort_order=asc
```

## Getting Started

### Prerequisites

- Docker Desktop
- Docker Compose
- Git

### Installation

Clone the repository:

```bash
git clone https://github.com/amanstackk/task-management-backend.git
cd task-management-backend
```

Create the environment configuration:

```bash
cp .env.example .env
```

Configure database credentials and a secure JWT secret in `.env`. The encoded PostgreSQL password must be URL-encoded for use in the database connection string.

Generate a secure secret using:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Start the application:

```bash
docker compose up -d --build --wait
```

Database migrations are applied automatically during API startup.

### Access the Application

- API: http://localhost:8001
- Swagger UI: http://localhost:8001/docs
- Health endpoint: http://localhost:8001/health

### Stop the Application

```bash
docker compose down
```

Database records are preserved using a named Docker volume.

## Database Design

The application uses two primary entities:

- **Users:** Account information, hashed passwords, and creation timestamps.
- **Tasks:** Task title, description, completion status, and owner reference.

A one-to-many relationship connects users to their tasks.

A composite index on `user_id` and `completed` supports user-specific task filtering.

## Testing

Configure a separate PostgreSQL test database using `TEST_DATABASE_URL`.

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the automated test suite:

```bash
python -m pytest -v
```

The test suite covers CRUD operations, authentication, authorization, input validation, user isolation, pagination, filtering, sorting, and error handling.

## Security

- Passwords are stored as hashes.
- JWT access tokens have expiration times.
- Users can access only their own tasks.
- Environment secrets are excluded from version control.
- The API container runs as a non-root user.
- PostgreSQL is not exposed directly to the host.
- The local API is bound to localhost.
- Python dependencies are checked using pip-audit.

## Engineering Concepts Demonstrated

- REST API design
- Relational database modeling
- Dependency injection
- Database session management
- Authentication and authorization
- Database indexing and migrations
- Integration testing
- Container networking
- Persistent storage
- Service health checks

## Future Improvements

- Refresh token rotation
- API rate limiting
- Continuous integration
- Structured logging and monitoring
- Production deployment with HTTPS
