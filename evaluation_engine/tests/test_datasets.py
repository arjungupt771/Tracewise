import os
import pytest
from evaluation_engine.datasets.loader import DatasetLoader
from evaluation_engine.datasets.models import DatasetSchema

def test_benchmark_200_json_validity():
    file_path = os.path.join(os.path.dirname(__file__), "..", "datasets", "benchmark_200.json")
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    dataset = DatasetLoader.from_json(content)
    assert isinstance(dataset, DatasetSchema)
    assert len(dataset.test_cases) == 200
    assert len(dataset.categories) == 9
    assert dataset.test_cases[0].case_id == "basic_001"
    assert dataset.test_cases[-1].case_id == "edge_015"

def test_jsonl_import_export():
    sample_jsonl = '{"case_id": "c1", "input": {"task": "test 1"}, "expected": {"must_complete": true}}\n{"case_id": "c2", "input": {"task": "test 2"}, "expected": {"must_complete": false}}'
    dataset = DatasetLoader.from_jsonl(sample_jsonl, "Test JSONL")
    assert len(dataset.test_cases) == 2
    assert dataset.test_cases[0].case_id == "c1"

    exported = DatasetLoader.to_jsonl(dataset)
    assert "c1" in exported and "c2" in exported

def test_csv_import():
    sample_csv = "case_id,category,task,required_tools,tags\ncsv_01,tool_usage,Check weather,weather_api,weather,fast"
    dataset = DatasetLoader.from_csv(sample_csv)
    assert len(dataset.test_cases) == 1
    case = dataset.test_cases[0]
    assert case.case_id == "csv_01"
    assert case.category == "tool_usage"
    assert case.expected["required_tools"] == ["weather_api"]
    assert "weather" in case.tags
