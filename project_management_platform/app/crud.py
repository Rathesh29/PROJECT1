from sqlalchemy.orm import Session
from . import models, schemas, auth

# 1. Pudhu User-a Create panna [cite: 10]
def create_user(db: Session, user: schemas.UserCreate):
    # Password-a hash panni secure-ah mathurom 
    hashed_password = auth.get_password_hash(user.password)
    db_user = models.User(
        username=user.username, 
        email=user.email, 
        hashed_password=hashed_password
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# Inside app/crud.py

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

# 2. Email moolamaaga User-a kandupidikka (Login-kku) [cite: 10]
def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def create_organisation(db: Session, org: schemas.OrganisationCreate):
    db_org = models.Organisation(name=org.name, description=org.description)
    db.add(db_org)
    db.commit()
    db.refresh(db_org)
    return db_org

def get_organisations(db: Session):
    return db.query(models.Organisation).all()

# 3. Pudhu Project create panna [cite: 11]
def create_project(db: Session, project: schemas.ProjectCreate, org_id: int):
    db_project = models.Project(**project.dict(), org_id=org_id)
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project

# 4. Task create panni assign panna [cite: 12]
def create_task(db: Session, task: schemas.TaskCreate):
    db_task = models.Task(
        title=task.title,
        description=task.description,
        status=task.status,
        project_id=task.project_id,
        owner_id=task.owner_id
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task

def get_tasks_by_project(db: Session, project_id: int):
    return db.query(models.Task).filter(models.Task.project_id == project_id).all()


def update_task_status(db: Session, task_id: int, status: str):
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if db_task:
        db_task.status = status
        db.commit()
        db.refresh(db_task)
    return db_task

# --- PROJECT CRUD ---
def create_project(db: Session, project: schemas.ProjectCreate, user_id: int):
    # Project create pannum podhu, entha user adhai create pannangalo avanga dhaan owner
    db_project = models.Project(
        title=project.title,
        description=project.description,
        owner_id=user_id
    )
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project

def get_projects(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Project).offset(skip).limit(limit).all()

def update_task_status(db: Session, task_id: int, new_status: str):
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if db_task:
        db_task.status = new_status
        db.commit()
        db.refresh(db_task)
    return db_task