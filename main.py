from fastapi import FastAPI
from pydantic import BaseModel
from fastapi import HTTPException
from fastapi import Depends
from sqlalchemy.orm import Session
from database import get_db
from models import Task
from sqlalchemy import select
from pydantic import EmailStr, Field
from datetime import datetime
from models import User
from security import hash_password
from sqlalchemy.exc import IntegrityError
from security import verify_password
from security import create_access_token
from dependencies import get_current_user



class TaskCreate(BaseModel):
    title: str
    description: str
    
class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    completed: bool | None = None
    
class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    completed: bool
    
class TasksResponse(BaseModel):
    tasks: list[TaskResponse]
    
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    
class UserResponse(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime
    
class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str

app = FastAPI()

def get_owned_task(task_id: int, user_id: int, db: Session) -> Task:
    task = db.execute(
        select(Task).where(
            Task.id == task_id,
            Task.user_id == user_id
        )
    ).scalar_one_or_none()

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return task

@app.get("/")
def home():
    return {"message": "Task Management Backend"}

@app.get("/health")
def status():
    return {"status": "healthy"}

@app.get("/tasks", response_model=TasksResponse)
def get_tasks(db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    tasks = db.execute(select(Task).where(Task.user_id == current_user.id)).scalars().all()
    
    return {"tasks": tasks}

@app.post("/tasks", response_model=TaskResponse, status_code=201)
def post_tasks(data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    
    new_task = Task(
        title = data.title,
        description = data.description,
        user_id=current_user.id
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    return new_task

@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_owned_task(task_id, current_user.id, db)

@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = get_owned_task(task_id, current_user.id, db)
    
    changes = data.model_dump(exclude_unset=True)

    if None in changes.values():
        raise HTTPException(status_code=422, detail="Fields cannot be null")

    for key, value in changes.items():
        setattr(task, key, value)

    db.commit()
    db.refresh(task)

    return task
    
@app.delete("/tasks/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = get_owned_task(task_id, current_user.id, db)
    db.delete(task)
    db.commit()

    return {"message": "Task deleted successfully"}
    
@app.post("/auth/register", response_model=UserResponse, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.execute(
        select(User).where(User.email == data.email)
    ).scalar_one_or_none()

    if existing_user:
        raise HTTPException(status_code=409, detail="User already exists")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password)
    )
    try:
        db.add(user)
        db.commit()
        
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="user already exists"
        )

    db.refresh(user)
    
    return user

@app.post("/auth/login", response_model=TokenResponse, status_code=200)
def login(data: UserLogin, db: Session = Depends(get_db)):
    query = select(User).where(User.email == data.email)
    result = db.execute(query)
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer"
    }
    
@app.get("/auth/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user