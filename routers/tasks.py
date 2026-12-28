from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import select, func, or_
from typing import Literal

from database import get_db
from models import Task, User
from schemas import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TasksResponse,
    ErrorResponse
)
from dependencies import get_current_user


router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
    responses={
        401: {
            "model": ErrorResponse,
            "description": "Authentication required or invalid token"
        },
        422: {
            "model": ErrorResponse,
            "description": "Validation failed"
        },
        500: {
            "model": ErrorResponse,
            "description": "Internal server error"
        }
    }
)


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


@router.get(
    "",
    response_model=TasksResponse,
    summary="List user tasks",
    description="Retrieve authenticated user's tasks with pagination, filtering, searching and sorting."
)
def get_tasks(
    limit: int = Query(
        default=10, ge=1, le=100,
        description="Maximum number of tasks to return"
    ),
    offset: int = Query(
        default=0, ge=0,
        description="Number of tasks to skip"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    completed: bool | None = Query(
        default=None,
        description="Filter tasks by completion status"
    ),
    search: str | None = Query(
        default=None, min_length=1, max_length=100,
        description="Search within task titles and descriptions"
    ),
    sort_by: Literal["id", "title", "completed"] = Query(
        default="id",
        description="Field used for sorting"
    ),
    sort_order: Literal["asc", "desc"] = Query(
        default="asc",
        description="Ascending or descending order"
    )
):
    conditions = [Task.user_id == current_user.id]

    if completed is not None:
        conditions.append(Task.completed == completed)

    if search is not None:
        conditions.append(
            or_(
                Task.title.ilike(f"%{search}%"),
                Task.description.ilike(f"%{search}%")
            )
        )

    sort_columns = {
        "id": Task.id,
        "title": Task.title,
        "completed": Task.completed
    }

    sort_column = sort_columns[sort_by]

    if sort_order == "asc":
        sorting = sort_column.asc()
    else:
        sorting = sort_column.desc()

    query = (
        select(Task)
        .where(*conditions)
        .order_by(sorting, Task.id.asc())
        .limit(limit)
        .offset(offset)
    )

    tasks = db.execute(query).scalars().all()

    total = db.execute(
        select(func.count(Task.id))
        .where(*conditions)
    ).scalar_one()

    return {
        "tasks": tasks,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": offset + len(tasks) < total
    }


@router.post(
    "",
    response_model=TaskResponse,
    status_code=201,
    summary="Create a task",
    description="Create a new task belonging to the authenticated user."
)
def post_tasks(
    data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_task = Task(
        title=data.title,
        description=data.description,
        user_id=current_user.id
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    return new_task


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Get task by ID",
    description="Retrieve a specific task owned by the authenticated user.",
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Task not found"
        }
    }
)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_owned_task(task_id, current_user.id, db)


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Update a task",
    description="Partially update the title, description or completion status of an owned task.",
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Task not found"
        }
    }
)
def update_task(
    task_id: int,
    data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = get_owned_task(task_id, current_user.id, db)

    changes = data.model_dump(exclude_unset=True)

    if None in changes.values():
        raise HTTPException(
            status_code=422,
            detail="Fields cannot be null"
        )

    for key, value in changes.items():
        setattr(task, key, value)

    db.commit()
    db.refresh(task)

    return task


@router.delete(
    "/{task_id}",
    summary="Delete a task",
    description="Permanently delete a task owned by the authenticated user.",
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Task not found"
        }
    }
)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = get_owned_task(task_id, current_user.id, db)

    db.delete(task)
    db.commit()

    return {"message": "Task deleted successfully"}