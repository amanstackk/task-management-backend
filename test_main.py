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
    
def test_create_task():
    response = client.post("/tasks", json={
        "title": "aman",
        "description": "lalu"
    })

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "aman"
    assert data["description"] == "lalu"
    assert data["completed"] is False
    assert type(data["id"]) is int
    assert data["id"] > 0
    
def test_get_task():
    response = client.post("/tasks", json={
            "title": "aman2",
            "description": "lalu2"
        })
    
    response = client.get(f"/tasks/{response.json()["id"]}")
    
    assert response.status_code == 200
    
    data = response.json()
    
    assert data["title"] == "aman2"
    assert data["description"] == "lalu2"

def test_get_tasks():
    response = client.post("/tasks", json={
        "title": "Task 1",
        "description": "Description 1"
    })
    assert response.status_code == 201
    task1 = response.json()

    response = client.post("/tasks", json={
        "title": "Task 2",
        "description": "Description 2"
    })
    assert response.status_code == 201
    task2 = response.json()

    response = client.get("/tasks")
    assert response.status_code == 200

    data = response.json()["tasks"]

    assert task1 in data
    assert task2 in data
    
def test_update_task():
    response = client.post("/tasks", json={
        "title": "aman3",
        "description": "lalu3"
    })
    task = response.json()
    
    assert response.status_code == 201
    
    response = client.patch(f"/tasks/{task["id"]}", json={
        "completed": True
    })
    
    assert response.status_code == 200
    
    updated_task = response.json()
    
    assert updated_task["completed"] is True
    assert updated_task["id"] == task["id"]
    assert updated_task["title"] == task["title"]
    assert updated_task["description"] == task["description"]
    
def test_delete_task():
    response = client.post("/tasks", json = {
        "title": "aman4",
        "description": "lalu4"
    }) 
    assert response.status_code == 201
    
    task_id = response.json()["id"]
    response = client.delete(f"/tasks/{task_id}")
    
    assert response.status_code == 200
    assert response.json() ==  {"message": "Task deleted successfully"}
    
    response = client.get(f"/tasks/{task_id}")
    
    assert response.status_code == 404
    
def test_create_invalid_task():
    response = client.post("/tasks", json={
        "description": "lalu"
    })

    assert response.status_code == 422

def test_get_nonexistent_task():
    response = client.get("/tasks/-1")
    
    assert response.status_code == 404
   
def test_update_null_field():
    response = client.post("/tasks", json={
        "title": "aman3",
        "description": "lalu3"
    })
    task = response.json()
    
    assert response.status_code == 201
    
    response = client.patch(f"/tasks/{task["id"]}", json={
        "title": None
    })
    
    assert response.status_code == 422
    
    response = client.get(f"/tasks/{task['id']}")

    assert response.status_code == 200
    assert response.json() == task