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

@pytest.fixture
def multiple_tasks(auth_headers):
    tasks = []

    for i in range(1, 6):
        response = client.post(
            "/tasks",
            json={
                "title": f"Task {i}",
                "description": f"Description {i}"
            },
            headers=auth_headers
        )

        assert response.status_code == 201
        tasks.append(response.json())

    return tasks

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
    
def test_default_pagination(auth_headers, multiple_tasks):
    response = client.get("/tasks", headers=auth_headers)

    assert response.status_code == 200

    data = response.json()

    assert len(data["tasks"]) == 5
    assert data["total"] == 5
    assert data["limit"] == 10
    assert data["offset"] == 0
    assert data["has_more"] is False
    
def test_custom_pagination(auth_headers, multiple_tasks):
    response = client.get(
        "/tasks?limit=2&offset=1",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["tasks"]) == 2
    assert data["total"] == 5
    assert data["limit"] == 2
    assert data["offset"] == 1
    assert data["has_more"] is True

    assert data["tasks"][0]["title"] == "Task 2"
    assert data["tasks"][1]["title"] == "Task 3"
    
@pytest.mark.parametrize(
    "query",
    [
        "limit=0",
        "limit=101",
        "offset=-1"
    ]
)
def test_invalid_pagination(auth_headers, query):
    response = client.get(
        f"/tasks?{query}",
        headers=auth_headers
    )

    assert response.status_code == 422

def test_filter_completed(auth_headers, multiple_tasks):
    task_id = multiple_tasks[0]["id"]

    response = client.patch(
        f"/tasks/{task_id}",
        json={"completed": True},
        headers=auth_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/tasks?completed=true",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["tasks"][0]["id"] == task_id
    assert data["tasks"][0]["completed"] is True
    
def test_filter_incomplete(auth_headers, multiple_tasks):
    response = client.get(
        "/tasks?completed=false",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 5
    assert all(
        task["completed"] is False
        for task in data["tasks"]
    )
    
@pytest.mark.parametrize(
    "search, expected_total",
    [
        ("Task 2", 1),
        ("Description 3", 1),
        ("TASK", 5),
        ("nonexistent", 0)
    ]
)
def test_search_tasks(
    auth_headers,
    multiple_tasks,
    search,
    expected_total
):
    response = client.get(
        "/tasks",
        params={"search": search},
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == expected_total
    assert len(data["tasks"]) == expected_total
    
@pytest.mark.parametrize(
    "sort_order",
    ["asc", "desc"]
)
def test_sort_tasks(
    auth_headers,
    multiple_tasks,
    sort_order
):
    response = client.get(
        "/tasks",
        params={
            "sort_by": "title",
            "sort_order": sort_order
        },
        headers=auth_headers
    )

    assert response.status_code == 200

    titles = [
        task["title"]
        for task in response.json()["tasks"]
    ]

    assert titles == sorted(
        [task["title"] for task in multiple_tasks],
        reverse=(sort_order == "desc")
    )
    
@pytest.mark.parametrize(
    "query",
    [
        "sort_by=invalid",
        "sort_order=invalid"
    ]
)
def test_invalid_sorting(auth_headers, query):
    response = client.get(
        f"/tasks?{query}",
        headers=auth_headers
    )

    assert response.status_code == 422
    
def test_combined_filters(auth_headers, multiple_tasks):
    task_id = multiple_tasks[0]["id"]

    client.patch(
        f"/tasks/{task_id}",
        json={"completed": True},
        headers=auth_headers
    )

    response = client.get(
        "/tasks",
        params={
            "completed": True,
            "search": "Task"
        },
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert data["tasks"][0]["id"] == task_id

def test_user_task_isolation(auth_headers, multiple_tasks):
    credentials = {
        "email": "another@example.com",
        "password": "AnotherPassword123"
    }

    client.post("/auth/register", json=credentials)

    login = client.post("/auth/login", json=credentials)

    token = login.json()["access_token"]

    another_headers = {
        "Authorization": f"Bearer {token}"
    }

    response = client.get(
        "/tasks",
        headers=another_headers
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["tasks"] == []
    
def test_cannot_access_another_users_task(
    auth_headers,
    multiple_tasks
):
    task_id = multiple_tasks[0]["id"]

    credentials = {
        "email": "another@example.com",
        "password": "AnotherPassword123"
    }

    client.post("/auth/register", json=credentials)

    login = client.post("/auth/login", json=credentials)

    another_headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = client.get(
        f"/tasks/{task_id}",
        headers=another_headers
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == 404
    
def test_standardized_validation_error(auth_headers):
    response = client.get(
        "/tasks?limit=500",
        headers=auth_headers
    )

    assert response.status_code == 422

    data = response.json()

    assert data["error"]["code"] == 422
    assert data["error"]["message"] == "Validation failed"
    assert isinstance(data["error"]["details"], list)
    
def test_standardized_http_error(auth_headers):
    response = client.get(
        "/tasks/-1",
        headers=auth_headers
    )

    assert response.status_code == 404

    data = response.json()

    assert data == {
        "error": {
            "code": 404,
            "message": "Task not found",
            "details": None
        }
    }
# ==========================================
# V4 FINAL TESTS
# ==========================================

@pytest.mark.parametrize("offset", [5, 10])
def test_pagination_out_of_range(
    auth_headers, multiple_tasks, offset
):
    response = client.get(
        "/tasks",
        params={"offset": offset},
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["tasks"] == []
    assert data["total"] == 5
    assert data["has_more"] is False


def test_empty_task_list(auth_headers):
    response = client.get(
        "/tasks",
        headers=auth_headers
    )

    assert response.status_code == 200

    assert response.json() == {
        "tasks": [],
        "total": 0,
        "limit": 10,
        "offset": 0,
        "has_more": False
    }


def test_last_page(auth_headers, multiple_tasks):
    response = client.get(
        "/tasks",
        params={"limit": 2, "offset": 4},
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["tasks"]) == 1
    assert data["total"] == 5
    assert data["has_more"] is False
    assert data["tasks"][0]["id"] == multiple_tasks[4]["id"]


@pytest.mark.parametrize("search", ["", "a" * 101])
def test_invalid_search(auth_headers, search):
    response = client.get(
        "/tasks",
        params={"search": search},
        headers=auth_headers
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == 422


def test_sorting_tie_breaker(auth_headers):
    task_ids = []

    for _ in range(3):
        response = client.post(
            "/tasks",
            json={
                "title": "Same title",
                "description": "Testing tie breaker"
            },
            headers=auth_headers
        )

        assert response.status_code == 201
        task_ids.append(response.json()["id"])

    response = client.get(
        "/tasks",
        params={
            "sort_by": "title",
            "sort_order": "desc"
        },
        headers=auth_headers
    )

    assert response.status_code == 200

    returned_ids = [
        task["id"]
        for task in response.json()["tasks"]
    ]

    assert returned_ids == sorted(task_ids)


def test_combined_query_parameters(
    auth_headers, multiple_tasks
):
    response = client.get(
        "/tasks",
        params={
            "completed": False,
            "search": "Task",
            "sort_by": "title",
            "sort_order": "desc",
            "limit": 2,
            "offset": 1
        },
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 5
    assert data["limit"] == 2
    assert data["offset"] == 1
    assert data["has_more"] is True

    assert [
        task["title"] for task in data["tasks"]
    ] == ["Task 4", "Task 3"]


def test_filtered_user_isolation(
    auth_headers, second_user_headers, multiple_tasks
):
    response = client.post(
        "/tasks",
        json={
            "title": "Task 6",
            "description": "Second user's task"
        },
        headers=second_user_headers
    )

    assert response.status_code == 201
    second_task_id = response.json()["id"]

    response = client.get(
        "/tasks",
        params={
            "search": "Task",
            "completed": False
        },
        headers=second_user_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert len(data["tasks"]) == 1
    assert data["tasks"][0]["id"] == second_task_id


def test_standardized_authentication_error():
    response = client.get("/tasks")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"

    assert response.json() == {
        "error": {
            "code": 401,
            "message": "Invalid or missing authentication token",
            "details": None
        }
    }


def test_internal_server_error():
    def failing_dependency():
        raise RuntimeError("Sensitive internal information")

    original_override = app.dependency_overrides.get(get_db)

    app.dependency_overrides[get_db] = failing_dependency

    try:
        with TestClient(
            app,
            raise_server_exceptions=False
        ) as error_client:

            response = error_client.post(
                "/auth/login",
                json={
                    "email": "test@example.com",
                    "password": "TestPassword123"
                }
            )

        assert response.status_code == 500

        assert response.json() == {
            "error": {
                "code": 500,
                "message": "Internal server error",
                "details": None
            }
        }

        assert "Sensitive internal information" not in response.text

    finally:
        if original_override is not None:
            app.dependency_overrides[get_db] = original_override
        else:
            app.dependency_overrides.pop(get_db, None)


def test_openapi_documentation():
    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()
    paths = schema["paths"]

    assert "/tasks" in paths
    assert "/tasks/{task_id}" in paths
    assert "/auth/register" in paths
    assert "/auth/login" in paths
    assert "/auth/me" in paths
    assert "/health" in paths

    assert "404" in paths["/tasks/{task_id}"]["get"]["responses"]
    assert "401" in paths["/tasks"]["get"]["responses"]
    assert "422" in paths["/tasks"]["get"]["responses"]
    assert "500" in paths["/tasks"]["get"]["responses"]
    assert "409" in paths["/auth/register"]["post"]["responses"]

    assert "ErrorResponse" in schema["components"]["schemas"]
    
