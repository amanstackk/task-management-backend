from fastapi import FastAPI
from pydantic import BaseModel
from fastapi import HTTPException
from fastapi import Depends
from sqlalchemy.orm import Session
from database import get_db
from models import Task
from sqlalchemy import select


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


app = FastAPI()


@app.get("/")
def home():
    return {"message": "Task Management Backend"}

@app.get("/health")
def status():
    return {"status": "healthy"}

@app.get("/tasks", response_model=TasksResponse)
def get_tasks(db: Session = Depends(get_db)):
    tasks = db.execute(select(Task)).scalars().all()
    
    return {"tasks": tasks}

@app.post("/tasks", response_model=TaskResponse, status_code=201)
def post_tasks(data: TaskCreate, db: Session = Depends(get_db)):
    
    new_task = Task(
        title = data.title,
        description = data.description
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    return new_task

@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return task

@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    data: TaskUpdate,
    db: Session = Depends(get_db)
):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    changes = data.model_dump(exclude_unset=True)

    if None in changes.values():
        raise HTTPException(status_code=422, detail="Fields cannot be null")

    for key, value in changes.items():
        setattr(task, key, value)

    db.commit()
    db.refresh(task)

    return task
    
@app.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    db.delete(task)
    db.commit()

    return {"message": "Task deleted successfully"}
    
