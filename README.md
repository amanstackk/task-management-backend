# Task Management Backend

A multi-user RESTful task management backend built with FastAPI and PostgreSQL, featuring secure authentication, user-specific task management, persistent storage, automated testing, and containerized deployment.

## Features

- Complete task CRUD operations
- User registration and authentication
- JWT-based authorization
- Secure password hashing
- User-specific task ownership and access control
- Persistent PostgreSQL storage
- SQLAlchemy ORM and database session management
- Database migrations using Alembic
- Request and response validation using Pydantic
- Pagination, filtering, and sorting
- Structured error handling
- Automated unit and integration testing
- Interactive API documentation
- Docker-based deployment
- Environment-based configuration
- Application health monitoring

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Programming language |
| FastAPI | REST API framework |
| PostgreSQL | Relational database |
| SQLAlchemy | Object-relational mapping |
| Alembic | Database migrations |
| Pydantic | Data validation and serialization |
| JWT | Authentication and authorization |
| Uvicorn | ASGI server |
| pytest | Automated testing |
| Docker | Containerization |
| Docker Compose | Multi-container orchestration |

## System Architecture

```text
Client
  |
  v
FastAPI REST API
  |
  v
Request Validation
  |
  v
Authentication & Authorization
  |
  v
Business Logic
  |
  v
SQLAlchemy ORM
  |
  v
PostgreSQL Database
```

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | /auth/register | Register a new user |
| POST | /auth/login | Authenticate user and generate access token |

### Task Management

| Method | Endpoint | Description |
|---|---|---|
| GET | /tasks | Retrieve authenticated user's tasks |
| POST | /tasks | Create a new task |
| GET | /tasks/{task_id} | Retrieve a specific task |
| PATCH | /tasks/{task_id} | Partially update a task |
| DELETE | /tasks/{task_id} | Delete a task |

### System

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application information |
| GET | /health | Application health check |
| GET | /docs | Interactive Swagger documentation |
| GET | /redoc | Alternative API documentation |

## Database Design

### Users

| Field | Description |
|---|---|
| id | Unique user identifier |
| email | Unique email address |
| password_hash | Securely hashed password |
| created_at | Account creation timestamp |

### Tasks

| Field | Description |
|---|---|
| id | Unique task identifier |
| user_id | Foreign key referencing the task owner |
| title | Task title |
| description | Task description |
| completed | Task completion status |
| created_at | Task creation timestamp |
| updated_at | Last modification timestamp |

### Entity Relationship

```text
Users (1) ─────────── (N) Tasks
```

Each user can own multiple tasks, while each task belongs to exactly one user.

## Getting Started

### Prerequisites

- Python 3.12 or above
- PostgreSQL
- Git
- Docker and Docker Compose (optional)

### Clone the Repository

```bash
git clone https://github.com/amanstackk/task-management-backend.git
cd task-management-backend
```

### Create a Virtual Environment

```bash
python -m venv .venv
```

Windows (Git Bash):

```bash
source .venv/Scripts/activate
```

Linux/macOS:

```bash
source .venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Environment Configuration

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql://username:password@localhost:5432/task_management
SECRET_KEY=your_secure_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### Apply Database Migrations

```bash
alembic upgrade head
```

### Start the Application

```bash
uvicorn main:app --reload
```

The application runs at:

```text
http://127.0.0.1:8000
```

## API Usage

### Create a Task

```http
POST /tasks
Authorization: Bearer <access_token>
Content-Type: application/json
```

Request body:

```json
{
    "title": "Complete backend project",
    "description": "Implement database integration"
}
```

### Update a Task

```http
PATCH /tasks/1
Authorization: Bearer <access_token>
Content-Type: application/json
```

Request body:

```json
{
    "completed": true
}
```

## API Documentation

FastAPI automatically generates interactive API documentation.

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI Schema: http://127.0.0.1:8000/openapi.json

## Testing

Run the automated test suite:

```bash
python -m pytest -v
```

The test suite covers:

- Task creation, retrieval, updating, and deletion
- Request and response validation
- Invalid input handling
- Authentication and authorization
- Task ownership and access control
- Database persistence
- Test isolation
- Application health checks

## Docker Deployment

Build and start the application and database containers:

```bash
docker compose up --build
```

Stop the containers:

```bash
docker compose down
```

## Security

- Secure password hashing
- Expiring JWT access tokens
- Protected API endpoints
- User-level resource authorization
- Input validation using Pydantic
- Explicit response schemas to prevent accidental data exposure
- Environment-based secret management
- Parameterized database operations through SQLAlchemy

## Engineering Practices

- Separation of concerns
- RESTful API design
- Relational database normalization
- Database indexing
- Connection pooling
- Dependency injection
- Consistent HTTP status codes
- Automated regression testing
- Database schema versioning
- Reproducible containerized environments

## Author

Aman Shrivastava

B.Tech — Computer Science and Engineering

GitHub: [amanstackk](https://github.com/amanstackk)