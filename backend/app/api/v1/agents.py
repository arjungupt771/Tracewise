from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from backend.app.core.database import get_db
from backend.app.models.entities import Agent, AgentVersion, Project
from backend.app.schemas.schemas import (
    AgentCreate, AgentResponse, AgentVersionCreate, AgentVersionResponse
)
from backend.app.services.repository import BaseRepository

router = APIRouter(prefix="/agents", tags=["agents"])

@router.post("", response_model=AgentResponse)
def register_agent(data: AgentCreate, db: Session = Depends(get_db)):
    proj_repo = BaseRepository(Project, db)
    if not proj_repo.get(data.project_id):
        raise HTTPException(status_code=404, detail="Project not found")

    agent_repo = BaseRepository(Agent, db)
    agent = agent_repo.create(
        project_id=data.project_id,
        name=data.name,
        description=data.description,
        adapter_type=data.adapter_type
    )
    return agent

@router.get("", response_model=List[AgentResponse])
def list_agents(project_id: str = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    agent_repo = BaseRepository(Agent, db)
    filters = {"project_id": project_id} if project_id else {}
    return agent_repo.list(skip=skip, limit=limit, **filters)

@router.get("/{agent_id}", response_model=AgentResponse)
def get_agent(agent_id: str, db: Session = Depends(get_db)):
    agent_repo = BaseRepository(Agent, db)
    agent = agent_repo.get(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent

@router.post("/{agent_id}/versions", response_model=AgentVersionResponse)
def create_agent_version(agent_id: str, data: AgentVersionCreate, db: Session = Depends(get_db)):
    agent_repo = BaseRepository(Agent, db)
    agent = agent_repo.get(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    ver_repo = BaseRepository(AgentVersion, db)
    version = ver_repo.create(
        agent_id=agent_id,
        version=data.version,
        system_prompt=data.system_prompt,
        model_name=data.model_name,
        model_parameters=data.model_parameters,
        tools_schema=data.tools_schema,
        config=data.config
    )
    return version
