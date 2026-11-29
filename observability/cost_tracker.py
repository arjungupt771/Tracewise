from typing import Dict, Any, Optional

# Pricing catalog in USD per 1 Million tokens
MODEL_PRICING_CATALOG: Dict[str, Dict[str, float]] = {
    # OpenAI
    "gpt-4o": {"input": 5.00, "output": 15.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4-turbo": {"input": 10.00, "output": 30.00},
    "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},

    # Anthropic
    "claude-3-5-sonnet": {"input": 3.00, "output": 15.00},
    "claude-3-opus": {"input": 15.00, "output": 75.00},
    "claude-3-haiku": {"input": 0.25, "output": 1.25},

    # Google Gemini
    "gemini-1.5-pro": {"input": 3.50, "output": 10.50},
    "gemini-1.5-flash": {"input": 0.35, "output": 1.05},

    # Mistral
    "mistral-large": {"input": 2.00, "output": 6.00},
    "mistral-small": {"input": 0.20, "output": 0.60},

    # Ollama / Local Models (Zero direct provider cost)
    "ollama/llama3": {"input": 0.0, "output": 0.0},
    "ollama/mistral": {"input": 0.0, "output": 0.0},
    "mock": {"input": 0.50, "output": 1.50}
}

class CostTracker:
    """
    Tracks and estimates financial expenditure for agent executions
    based on versioned model token rates.
    """

    @classmethod
    def calculate_cost(
        cls,
        model_name: str,
        prompt_tokens: int,
        completion_tokens: int
    ) -> float:
        clean_model = model_name.lower().strip()
        rates = None
        for key, r in MODEL_PRICING_CATALOG.items():
            if key in clean_model:
                rates = r
                break

        if not rates:
            # Default fallback rate (standard tier)
            rates = {"input": 1.00, "output": 3.00}

        prompt_cost = (prompt_tokens / 1_000_000.0) * rates["input"]
        completion_cost = (completion_tokens / 1_000_000.0) * rates["output"]
        return round(prompt_cost + completion_cost, 6)

    @classmethod
    def calculate_cpst(cls, total_cost_usd: float, successful_tasks: int) -> float:
        """Cost per Successful Task (CPST)."""
        if successful_tasks <= 0:
            return total_cost_usd
        return round(total_cost_usd / successful_tasks, 6)
