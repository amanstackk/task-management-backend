from database import SessionLocal
from models import User
from sqlalchemy import select
from sqlalchemy.orm import selectinload


with SessionLocal() as db:
    users = db.execute(
        select(User).options(selectinload(User.tasks))
    ).scalars().all()
    
    for user in users:
        print(user.id, user.tasks)
        