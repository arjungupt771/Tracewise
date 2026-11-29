from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.entities import TraceRecord, SpanRecord
from backend.app.services.repository import BaseRepository

router = APIRouter(prefix="/traces", tags=["traces"])

@router.get("/{trace_id}")
def get_trace(trace_id: str, db: Session = Depends(get_db)):
    trace_repo = BaseRepository(TraceRecord, db)
    trace = trace_repo.get(trace_id)
    if not trace:
        raise HTTPException(status_code=404, detail="Trace not found")

    span_repo = BaseRepository(SpanRecord, db)
    spans = span_repo.list(limit=200, trace_id=trace_id)

    return {
        "trace_id": trace.id,
        "run_id": trace.run_id,
        "test_case_id": trace.test_case_id,
        "duration_ms": trace.duration_ms,
        "spans": [
            {
                "span_id": s.id,
                "parent_span_id": s.parent_span_id,
                "name": s.name,
                "span_type": s.span_type,
                "start_time_ms": s.start_time_ms,
                "end_time_ms": s.end_time_ms,
                "duration_ms": s.duration_ms,
                "attributes": s.attributes,
                "events": s.events,
                "status_code": s.status_code,
                "status_message": s.status_message
            }
            for s in spans
        ]
    }

@router.get("/{trace_id}/waterfall")
def get_trace_waterfall(trace_id: str, db: Session = Depends(get_db)):
    trace_repo = BaseRepository(TraceRecord, db)
    trace = trace_repo.get(trace_id)
    if not trace:
        raise HTTPException(status_code=404, detail="Trace not found")

    span_repo = BaseRepository(SpanRecord, db)
    spans = span_repo.list(limit=200, trace_id=trace_id)

    # Format into nested tree
    span_map = {
        s.id: {
            "span_id": s.id,
            "parent_span_id": s.parent_span_id,
            "name": s.name,
            "span_type": s.span_type,
            "start_time_ms": s.start_time_ms,
            "end_time_ms": s.end_time_ms,
            "duration_ms": s.duration_ms,
            "attributes": s.attributes,
            "status_code": s.status_code,
            "children": []
        }
        for s in spans
    }

    roots = []
    for s_id, s_data in span_map.items():
        p_id = s_data.get("parent_span_id")
        if p_id and p_id in span_map and p_id != s_id:
            span_map[p_id]["children"].append(s_data)
        else:
            roots.append(s_data)

    return {
        "trace_id": trace.id,
        "duration_ms": trace.duration_ms,
        "root_spans": roots
    }
