from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

BENCHMARK_CATEGORIES = [
    "basic_execution",
    "tool_usage",
    "multi_step",
    "reasoning",
    "retrieval",
    "memory",
    "error_recovery",
    "security",
    "edge_cases"
]

class TestCaseSchema(BaseModel):
    __test__ = False
    case_id: str
    category: str = "basic_execution"
    input: Dict[str, Any]  # {"task": "Find the weather in Delhi", "context": {...}}
    expected: Dict[str, Any]  # {"required_tools": [...], "expected_outcome": "...", "must_complete": True}
    constraints: Dict[str, Any] = Field(default_factory=dict)  # {"max_tool_calls": 5, "max_retries": 2}
    tags: List[str] = Field(default_factory=list)

class DatasetSchema(BaseModel):
    name: str
    version: str = "1.0.0"
    description: Optional[str] = None
    categories: List[str] = Field(default_factory=list)
    test_cases: List[TestCaseSchema]
