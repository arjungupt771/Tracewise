import json
import csv
from io import StringIO
from typing import List, Dict, Any, Union
from evaluation_engine.datasets.models import TestCaseSchema, DatasetSchema, BENCHMARK_CATEGORIES

class DatasetLoader:
    """
    Utility for parsing, validating, importing, and exporting benchmark datasets
    in JSON, JSONL, and CSV formats.
    """

    @staticmethod
    def from_json(json_str: str) -> DatasetSchema:
        data = json.loads(json_str)
        if isinstance(data, list):
            # List of test cases
            cases = [TestCaseSchema(**c) for c in data]
            categories = list({c.category for c in cases})
            return DatasetSchema(name="Imported Dataset", test_cases=cases, categories=categories)
        return DatasetSchema(**data)

    @staticmethod
    def from_jsonl(jsonl_str: str, dataset_name: str = "Imported JSONL Dataset") -> DatasetSchema:
        cases: List[TestCaseSchema] = []
        for line_num, line in enumerate(jsonl_str.strip().split("\n"), start=1):
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                cases.append(TestCaseSchema(**item))
            except Exception as e:
                raise ValueError(f"Invalid JSON at line {line_num}: {e}")
        
        categories = list({c.category for c in cases})
        return DatasetSchema(name=dataset_name, test_cases=cases, categories=categories)

    @staticmethod
    def from_csv(csv_str: str, dataset_name: str = "Imported CSV Dataset") -> DatasetSchema:
        cases: List[TestCaseSchema] = []
        reader = csv.DictReader(StringIO(csv_str))
        for row_idx, row in enumerate(reader, start=1):
            case_id = row.get("case_id") or f"case_{row_idx:03d}"
            category = row.get("category", "basic_execution")
            if category not in BENCHMARK_CATEGORIES:
                category = "basic_execution"

            # Parse JSON or string fields
            task_text = row.get("task") or row.get("prompt") or ""
            input_payload = {"task": task_text}
            
            expected_payload = {}
            if "required_tools" in row and row["required_tools"]:
                try:
                    expected_payload["required_tools"] = json.loads(row["required_tools"])
                except Exception:
                    expected_payload["required_tools"] = [t.strip() for t in row["required_tools"].split(",") if t.strip()]
            
            if "expected_outcome" in row:
                expected_payload["expected_outcome"] = row["expected_outcome"]

            tags = [t.strip() for t in row.get("tags", "").split(",") if t.strip()]

            cases.append(
                TestCaseSchema(
                    case_id=case_id,
                    category=category,
                    input=input_payload,
                    expected=expected_payload,
                    tags=tags
                )
            )

        categories = list({c.category for c in cases})
        return DatasetSchema(name=dataset_name, test_cases=cases, categories=categories)

    @staticmethod
    def to_json(dataset: DatasetSchema, indent: int = 2) -> str:
        return json.dumps(dataset.model_dump(), indent=indent)

    @staticmethod
    def to_jsonl(dataset: DatasetSchema) -> str:
        lines = [json.dumps(c.model_dump()) for c in dataset.test_cases]
        return "\n".join(lines)
