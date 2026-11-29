import time
import uuid
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from observability.redaction import RedactionEngine

class Span(BaseModel):
    span_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:16])
    trace_id: str
    parent_span_id: Optional[str] = None
    name: str
    span_type: str  # AGENT, LLM, TOOL, EVALUATOR
    start_time_ms: float = Field(default_factory=lambda: time.time() * 1000.0)
    end_time_ms: Optional[float] = None
    duration_ms: float = 0.0
    attributes: Dict[str, Any] = Field(default_factory=dict)
    events: List[Dict[str, Any]] = Field(default_factory=list)
    status_code: str = "OK"  # OK | ERROR
    status_message: Optional[str] = None

    def end(self, status_code: str = "OK", error: Optional[str] = None):
        self.end_time_ms = time.time() * 1000.0
        self.duration_ms = round(self.end_time_ms - self.start_time_ms, 2)
        self.status_code = status_code
        if error:
            self.status_message = str(error)
            self.events.append({
                "name": "exception",
                "timestamp_ms": self.end_time_ms,
                "attributes": {"exception.message": str(error)}
            })

class Trace(BaseModel):
    trace_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    run_id: str
    test_case_id: Optional[str] = None
    root_span_id: Optional[str] = None
    spans: List[Span] = Field(default_factory=list)
    start_time_ms: float = Field(default_factory=lambda: time.time() * 1000.0)
    end_time_ms: Optional[float] = None
    duration_ms: float = 0.0

    def start_span(
        self,
        name: str,
        span_type: str,
        parent_span_id: Optional[str] = None,
        attributes: Optional[Dict[str, Any]] = None
    ) -> Span:
        # Sanitize attributes via RedactionEngine
        clean_attrs = RedactionEngine.redact_data(attributes or {})
        
        span = Span(
            trace_id=self.trace_id,
            parent_span_id=parent_span_id or self.root_span_id,
            name=name,
            span_type=span_type,
            attributes=clean_attrs
        )
        if not self.root_span_id:
            self.root_span_id = span.span_id
        self.spans.append(span)
        return span

    def close(self):
        self.end_time_ms = time.time() * 1000.0
        self.duration_ms = round(self.end_time_ms - self.start_time_ms, 2)

    def to_waterfall_format(self) -> Dict[str, Any]:
        """
        Formats spans into a nested waterfall tree for UI rendering.
        """
        span_map = {s.span_id: s.model_dump() for s in self.spans}
        for s in span_map.values():
            s["children"] = []

        root_spans = []
        for s_id, s_data in span_map.items():
            parent_id = s_data.get("parent_span_id")
            if parent_id and parent_id in span_map and parent_id != s_id:
                span_map[parent_id]["children"].append(s_data)
            else:
                root_spans.append(s_data)

        return {
            "trace_id": self.trace_id,
            "duration_ms": self.duration_ms,
            "root_spans": root_spans
        }

    def export_langfuse_json(self) -> Dict[str, Any]:
        """
        Exports trace in Langfuse-compatible JSON schema.
        """
        return {
            "id": self.trace_id,
            "name": f"test_case_{self.test_case_id}",
            "metadata": {"run_id": self.run_id},
            "spans": [
                {
                    "id": s.span_id,
                    "parent_observation_id": s.parent_span_id,
                    "name": s.name,
                    "type": s.span_type,
                    "start_time": s.start_time_ms,
                    "end_time": s.end_time_ms,
                    "input": s.attributes.get("input"),
                    "output": s.attributes.get("output"),
                    "level": "ERROR" if s.status_code == "ERROR" else "DEFAULT"
                }
                for s in self.spans
            ]
        }
