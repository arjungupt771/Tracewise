from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
import json

from backend.app.core.database import get_db
from backend.app.models.entities import Dataset, TestCase, Project
from backend.app.schemas.schemas import (
    DatasetCreate, DatasetResponse, TestCaseCreate, TestCaseResponse
)
from backend.app.services.repository import BaseRepository
from evaluation_engine.datasets.loader import DatasetLoader

router = APIRouter(prefix="/datasets", tags=["datasets"])

@router.post("", response_model=DatasetResponse)
def create_dataset(data: DatasetCreate, db: Session = Depends(get_db)):
    proj_repo = BaseRepository(Project, db)
    if not proj_repo.get(data.project_id):
        raise HTTPException(status_code=404, detail="Project not found")

    ds_repo = BaseRepository(Dataset, db)
    dataset = ds_repo.create(
        project_id=data.project_id,
        name=data.name,
        description=data.description,
        version=data.version,
        total_cases=0,
        categories=[]
    )
    return dataset

@router.get("", response_model=List[DatasetResponse])
def list_datasets(project_id: str = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    ds_repo = BaseRepository(Dataset, db)
    filters = {"project_id": project_id} if project_id else {}
    return ds_repo.list(skip=skip, limit=limit, **filters)

@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(dataset_id: str, db: Session = Depends(get_db)):
    ds_repo = BaseRepository(Dataset, db)
    dataset = ds_repo.get(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset

@router.post("/{dataset_id}/cases", response_model=TestCaseResponse)
def add_test_case(dataset_id: str, data: TestCaseCreate, db: Session = Depends(get_db)):
    ds_repo = BaseRepository(Dataset, db)
    dataset = ds_repo.get(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if dataset.is_immutable:
        raise HTTPException(status_code=400, detail="Dataset is immutable as it has already been used in completed runs")

    case_repo = BaseRepository(TestCase, db)
    case = case_repo.create(
        dataset_id=dataset_id,
        external_id=data.case_id,
        category=data.category,
        input_payload=data.input_payload,
        expected_output=data.expected_output,
        constraints=data.constraints,
        tags=data.tags
    )

    # Update dataset count and categories
    cats = list(set(dataset.categories or [] + [data.category]))
    ds_repo.update(dataset, total_cases=dataset.total_cases + 1, categories=cats)

    return TestCaseResponse(
        id=case.id,
        dataset_id=case.dataset_id,
        external_id=case.external_id,
        category=case.category,
        input_payload=case.input_payload,
        expected_output=case.expected_output,
        constraints=case.constraints,
        tags=case.tags,
        created_at=case.created_at
    )

@router.get("/{dataset_id}/cases", response_model=List[TestCaseResponse])
def list_test_cases(dataset_id: str, category: Optional[str] = None, skip: int = 0, limit: int = 200, db: Session = Depends(get_db)):
    case_repo = BaseRepository(TestCase, db)
    filters = {"dataset_id": dataset_id}
    if category:
        filters["category"] = category
    cases = case_repo.list(skip=skip, limit=limit, **filters)
    return [
        TestCaseResponse(
            id=c.id,
            dataset_id=c.dataset_id,
            external_id=c.external_id,
            category=c.category,
            input_payload=c.input_payload,
            expected_output=c.expected_output,
            constraints=c.constraints,
            tags=c.tags,
            created_at=c.created_at
        )
        for c in cases
    ]

@router.post("/{dataset_id}/import-json")
def import_dataset_json(dataset_id: str, payload: dict, db: Session = Depends(get_db)):
    ds_repo = BaseRepository(Dataset, db)
    dataset = ds_repo.get(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    case_repo = BaseRepository(TestCase, db)
    cases_data = payload.get("test_cases", [])
    categories_set = set(dataset.categories or [])

    count = 0
    for c in cases_data:
        cat = c.get("category", "basic_execution")
        categories_set.add(cat)
        case_repo.create(
            dataset_id=dataset_id,
            external_id=c.get("case_id", f"case_{count}"),
            category=cat,
            input_payload=c.get("input", {}),
            expected_output=c.get("expected", {}),
            constraints=c.get("constraints", {}),
            tags=c.get("tags", [])
        )
        count += 1

    ds_repo.update(
        dataset,
        total_cases=dataset.total_cases + count,
        categories=list(categories_set)
    )

    return {"status": "SUCCESS", "imported_count": count}
