from fastapi.testclient import TestClient
from main import app
import pytest
import main
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import get_db
from models import Base
import jwt
from datetime import datetime, timedelta, timezone
from security import SECRET_KEY, ALGORITHM


load_dotenv()

TEST_DATABASE_URL = os.environ["TEST_DATABASE_URL"]

test_engine = create_engine(TEST_DATABASE_URL)

TestingSessionLocal = sessionmaker(bind=test_engine)

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)
    
@pytest.fixture
def auth_headers():
    credentials = {
        "email": "test@example.com",
        "password": "TestPassword123"
    }

    register_response = client.post(
        "/auth/register",
        json=credentials
    )

    assert register_response.status_code == 201

    login_response = client.post(
        "/auth/login",
        json=credentials
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}
    
def override_get_db():
    test_db = TestingSessionLocal()
    
    try:
        yield test_db
    finally:
        test_db.close()
        
app.dependency_overrides[get_db] = override_get_db

def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
    
def test_create_task(auth_headers):
    response = client.post(
        "/tasks",
        json={
            "title": "aman",
            "description": "lalu"
        },
        headers=auth_headers
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "aman"
    assert data["description"] == "lalu"
    assert data["completed"] is False
    assert type(data["id"]) is int
    assert data["id"] > 0
    
def test_get_task(auth_headers):
    response = client.post(
        "/tasks", 
        json={
            "title": "aman2",
            "description": "lalu2"
        },
        headers=auth_headers
    )
    
    assert response.status_code == 201

    response = client.get(
        f"/tasks/{response.json()['id']}",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    
    data = response.json()
    
    assert data["title"] == "aman2"
    assert data["description"] == "lalu2"

def test_get_tasks(auth_headers):
    response = client.post(
        "/tasks", 
        json={
            "title": "Task 1",
            "description": "Description 1"
        },
        headers=auth_headers
    )
    assert response.status_code == 201
    task1 = response.json()

    response = client.post(
        "/tasks",
        json={
            "title": "Task 2",
            "description": "Description 2"
        },
        headers=auth_headers
    )
    assert response.status_code == 201
    task2 = response.json()

    response = client.get("/tasks", headers=auth_headers)
    assert response.status_code == 200

    data = response.json()["tasks"]

    assert task1 in data
    assert task2 in data
    
def test_update_task(auth_headers):
    response = client.post(
        "/tasks", 
        json={
            "title": "aman3",
            "description": "lalu3"
        },
        headers=auth_headers
    )
    task = response.json()
    
    assert response.status_code == 201
    
    response = client.patch(
        f"/tasks/{task["id"]}", 
        json={
            "completed": True
        },
        headers=auth_headers
    )
    
    assert response.status_code == 200
    
    updated_task = response.json()
    
    assert updated_task["completed"] is True
    assert updated_task["id"] == task["id"]
    assert updated_task["title"] == task["title"]
    assert updated_task["description"] == task["description"]
    
def test_delete_task(auth_headers):
    response = client.post(
        "/tasks", 
        json = {
            "title": "aman4",
            "description": "lalu4"
        },
        headers=auth_headers
    ) 
    assert response.status_code == 201
    
    task_id = response.json()["id"]
    response = client.delete(f"/tasks/{task_id}", headers=auth_headers)
    
    assert response.status_code == 200
    assert response.json() ==  {"message": "Task deleted successfully"}
    
    response = client.get(f"/tasks/{task_id}", headers=auth_headers)
    
    assert response.status_code == 404
    
def test_create_invalid_task(auth_headers):
    response = client.post(
        "/tasks", 
        json={
            "description": "lalu"
        },
        headers=auth_headers
    )

    assert response.status_code == 422

def test_get_nonexistent_task(auth_headers):
    response = client.get("/tasks/-1", headers=auth_headers)
    
    assert response.status_code == 404
   
def test_update_null_field(auth_headers):
    response = client.post(
        "/tasks", 
        json={
            "title": "aman3",
            "description": "lalu3"
        },
        headers=auth_headers
    )
    task = response.json()
    
    assert response.status_code == 201
    
    response = client.patch(
        f"/tasks/{task["id"]}", 
        json={
            "title": None
        },
        headers=auth_headers
    )
    
    assert response.status_code == 422
    
    response = client.get(f"/tasks/{task['id']}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == task
    
def test_register():
    response = client.post("/auth/register", json={
        "email": "new@example.com",
        "password": "Password123"
    })

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "new@example.com"
    assert "id" in data
    assert "password" not in data
    assert "password_hash" not in data
    
def test_duplicate_registration(auth_headers):
    response = client.post("/auth/register", json={
        "email": "test@example.com",
        "password": "TestPassword123"
    })

    assert response.status_code == 409
    

def test_invalid_email():
    response = client.post("/auth/register", json={
        "email": "invalid-email",
        "password": "Password123"
    })

    assert response.status_code == 422


def test_short_password():
    response = client.post("/auth/register", json={
        "email": "new@example.com",
        "password": "123"
    })

    assert response.status_code == 422
    
def test_login(auth_headers):
    response = client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "TestPassword123"
    })

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_invalid_login(auth_headers):
    response = client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "WrongPassword"
    })

    assert response.status_code == 401


def test_nonexistent_user_login():
    response = client.post("/auth/login", json={
        "email": "unknown@example.com",
        "password": "Password123"
    })

    assert response.status_code == 401


def test_get_me(auth_headers):
    response = client.get(
        "/auth/me",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"
    assert "password_hash" not in response.json()
    
def test_missing_token():
    response = client.get("/tasks")

    assert response.status_code == 401


def test_invalid_token():
    response = client.get("/tasks", headers={
        "Authorization": "Bearer invalid_token"
    })

    assert response.status_code == 401


def test_expired_token(auth_headers):
    user_response = client.get(
        "/auth/me",
        headers=auth_headers
    )

    assert user_response.status_code == 200
    user_id = user_response.json()["id"]

    expired_token = jwt.encode(
        {
            "sub": str(user_id),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1)
        },
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get("/tasks", headers={
        "Authorization": f"Bearer {expired_token}"
    })

    assert response.status_code == 401


def test_invalid_signature(auth_headers):
    user_response = client.get(
        "/auth/me",
        headers=auth_headers
    )

    assert user_response.status_code == 200

    fake_token = jwt.encode(
        {
            "sub": str(user_response.json()["id"]),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
        },
        "incorrect-signing-key-for-testing-only-123456789",
        algorithm=ALGORITHM
    )

    response = client.get("/tasks", headers={
        "Authorization": f"Bearer {fake_token}"
    })

    assert response.status_code == 401
    
@pytest.fixture
def second_user_headers():
    credentials = {
        "email": "second@example.com",
        "password": "Password456"
    }

    response = client.post(
        "/auth/register",
        json=credentials
    )

    assert response.status_code == 201

    response = client.post(
        "/auth/login",
        json=credentials
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def owned_task(auth_headers):
    response = client.post(
        "/tasks",
        json={
            "title": "Private task",
            "description": "Belongs to first user"
        },
        headers=auth_headers
    )

    assert response.status_code == 201

    return response.json()

def test_cannot_get_other_users_task(
    owned_task, second_user_headers
):
    response = client.get(
        f"/tasks/{owned_task['id']}",
        headers=second_user_headers
    )

    assert response.status_code == 404


def test_cannot_update_other_users_task(
    owned_task, second_user_headers, auth_headers
):
    response = client.patch(
        f"/tasks/{owned_task['id']}",
        json={"completed": True},
        headers=second_user_headers
    )

    assert response.status_code == 404

    response = client.get(
        f"/tasks/{owned_task['id']}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == owned_task


def test_cannot_delete_other_users_task(
    owned_task, second_user_headers, auth_headers
):
    response = client.delete(
        f"/tasks/{owned_task['id']}",
        headers=second_user_headers
    )

    assert response.status_code == 404

    response = client.get(
        f"/tasks/{owned_task['id']}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == owned_task


def test_task_list_isolation(
    owned_task, second_user_headers, auth_headers
):
    response = client.post(
        "/tasks",
        json={
            "title": "Second user's task",
            "description": "Private"
        },
        headers=second_user_headers
    )

    assert response.status_code == 201
    second_task = response.json()

    response = client.get(
        "/tasks",
        headers=second_user_headers
    )

    assert response.status_code == 200
    assert response.json()["tasks"] == [second_task]

    response = client.get(
        "/tasks",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["tasks"] == [owned_task]
    
