from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from backend.app.core.database import get_db
from backend.app.models.entities import Project
from backend.app.schemas.schemas import ProjectCreate, ProjectResponse
from backend.app.services.repository import BaseRepository

router = APIRouter(prefix="/projects", tags=["projects"])

@router.post("", response_model=ProjectResponse)
def create_project(data: ProjectCreate, db: Session = Depends(get_db)):
    repo = BaseRepository(Project, db)
    existing = repo.get_by(name=data.name)
    if existing:
        raise HTTPException(status_code=400, detail="Project with this name already exists")
    
    project = repo.create(
        name=data.name,
        description=data.description,
        settings=data.settings
    )
    return project

@router.get("", response_model=List[ProjectResponse])
def list_projects(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    repo = BaseRepository(Project, db)
    return repo.list(skip=skip, limit=limit)

@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: str, db: Session = Depends(get_db)):
    repo = BaseRepository(Project, db)
    project = repo.get(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project
