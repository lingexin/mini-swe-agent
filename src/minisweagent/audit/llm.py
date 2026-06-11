from dataclasses import dataclass
from typing import Any

import litellm


@dataclass
class AuditLLM:
    model_name: str
    model_kwargs: dict[str, Any] | None = None

    def query(self, prompt: str) -> str:
        response = litellm.completion(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            **(self.model_kwargs or {}),
        )
        content = response.choices[0].message.content or ""
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return "\n".join(item.get("text", "") for item in content if isinstance(item, dict))
        return str(content)
