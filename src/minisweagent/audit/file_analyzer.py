import json
from dataclasses import dataclass
from pathlib import Path

from minisweagent.audit.llm import AuditLLM


@dataclass
class FileIssue:
    file: str
    line: int
    severity: str
    issue_type: str
    description: str
    suggestion: str = ""


class FileAnalyzer:
    PROMPT_TEMPLATE = """你是一名资深代码审计专家。

请分析下面代码，检查以下方面并仅输出JSON数组：
1. 潜在Bug
2. 空指针风险
3. 边界条件问题
4. 安全漏洞
5. 性能问题
6. 异常处理缺失
7. 逻辑错误

返回格式示例：
[
  {{
    "file": "{file}",
    "line": 1,
    "severity": "high|medium|low",
    "type": "null_pointer",
    "description": "问题描述",
    "suggestion": "建议"
  }}
]

代码：
```{suffix}
{content}
```
"""

    def __init__(self, model: AuditLLM):
        self.model = model

    def analyze(self, path: Path) -> list[FileIssue]:
        content = path.read_text(encoding="utf-8", errors="ignore")
        prompt = self.PROMPT_TEMPLATE.format(file=path.as_posix(), suffix=path.suffix.lstrip("."), content=content[:20000])
        return self._parse_issues(path, self.model.query(prompt))

    def _parse_issues(self, path: Path, raw: str) -> list[FileIssue]:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return []
        if not isinstance(data, list):
            return []
        issues = []
        for item in data:
            if not isinstance(item, dict):
                continue
            issues.append(
                FileIssue(
                    file=item.get("file", path.as_posix()),
                    line=int(item.get("line", 1)),
                    severity=str(item.get("severity", "low")),
                    issue_type=str(item.get("type", "unknown")),
                    description=str(item.get("description", "")),
                    suggestion=str(item.get("suggestion", "")),
                )
            )
        return issues
