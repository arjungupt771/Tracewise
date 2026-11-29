from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from agent_adapters.base import ExecutionResult
from evaluation_engine.datasets.models import TestCaseSchema

class EvaluatorScore(BaseModel):
    evaluator_name: str
    evaluator_type: str  # DETERMINISTIC | LLM_JUDGE | COMPOSITE
    score: float  # [0.0 - 1.0]
    passed: bool
    reason: str
    evidence: List[str] = Field(default_factory=list)
    confidence: Optional[float] = 1.0
    details: Dict[str, Any] = Field(default_factory=dict)

class BaseEvaluator(ABC):
    """
    Abstract interface for all evaluators in Tracewise.
    Evaluates an ExecutionResult against a TestCaseSchema.
    """

    def __init__(self, name: str, evaluator_type: str = "DETERMINISTIC"):
        self.name = name
        self.evaluator_type = evaluator_type

    @abstractmethod
    async def evaluate(
        self,
        test_case: TestCaseSchema,
        execution_result: ExecutionResult
    ) -> EvaluatorScore:
        pass
