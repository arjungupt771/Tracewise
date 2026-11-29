import re
from typing import Any, Dict, List, Union

REDACTION_PATTERNS = [
    # API keys / Bearer tokens
    (re.compile(r'(?i)(bearer\s+)[a-zA-Z0-9_\-\.]{16,}'), r'\1[REDACTED_TOKEN]'),
    (re.compile(r'(?i)(api[_-]?key["\']?\s*[:=]\s*["\']?)[a-zA-Z0-9_\-]{16,}'), r'\1[REDACTED_API_KEY]'),
    (re.compile(r'(?i)(password["\']?\s*[:=]\s*["\']?)[^"\'\s]+'), r'\1[REDACTED_PASSWORD]'),
    (re.compile(r'(?i)(secret["\']?\s*[:=]\s*["\']?)[a-zA-Z0-9_\-]{16,}'), r'\1[REDACTED_SECRET]'),
    # Email addresses
    (re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'), '[REDACTED_EMAIL]'),
    # Credit card numbers
    (re.compile(r'\b(?:\d{4}[ -]?){3}\d{4}\b'), '[REDACTED_CC]')
]

class RedactionEngine:
    """
    Sanitizes sensitive information (API keys, credentials, PII)
    from execution inputs, outputs, and trace payloads.
    """

    @classmethod
    def redact_text(cls, text: str) -> str:
        if not text:
            return text
        result = text
        for pattern, replacement in REDACTION_PATTERNS:
            result = pattern.sub(replacement, result)
        return result

    @classmethod
    def redact_data(cls, data: Any) -> Any:
        if isinstance(data, str):
            return cls.redact_text(data)
        elif isinstance(data, dict):
            clean_dict = {}
            for k, v in data.items():
                if any(sec in k.lower() for sec in ["password", "secret", "token", "api_key", "auth"]):
                    clean_dict[k] = "[REDACTED_VALUE]"
                else:
                    clean_dict[k] = cls.redact_data(v)
            return clean_dict
        elif isinstance(data, list):
            return [cls.redact_data(item) for item in data]
        return data
