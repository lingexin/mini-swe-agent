from pathlib import Path

from minisweagent.audit.file_analyzer import FileIssue
from minisweagent.audit.llm import AuditLLM


class AutoFixer:
    PROMPT_TEMPLATE = """你是资深Python代码修复工程师。

请基于问题清单修复代码，并返回完整修复后的文件内容。
要求：
1. 仅返回修复后的完整代码
2. 不要解释
3. 保留原有功能，不相关代码不要改

文件路径: {path}

问题清单:
{issues}

原始代码:
```python
{content}
```
"""

    def __init__(self, model: AuditLLM):
        self.model = model

    def apply(self, project_root: Path, issues: list[FileIssue]) -> list[Path]:
        files = sorted({issue.file for issue in issues if issue.file})
        changed_files: list[Path] = []
        for file_str in files:
            file_path = Path(file_str)
            if not file_path.is_absolute():
                file_path = project_root / file_path
            if not file_path.exists() or not file_path.is_file():
                continue
            file_issues = [i for i in issues if i.file == file_str]
            original = file_path.read_text(encoding="utf-8", errors="ignore")
            prompt = self.PROMPT_TEMPLATE.format(
                path=file_path.as_posix(),
                issues="\n".join(f"- L{i.line} {i.issue_type}: {i.description}. 建议: {i.suggestion}" for i in file_issues),
                content=original[:30000],
            )
            fixed = self._extract_code(self.model.query(prompt))
            if fixed and fixed != original:
                file_path.write_text(fixed, encoding="utf-8")
                changed_files.append(file_path)
        return changed_files

    def _extract_code(self, response: str) -> str:
        if "```" not in response:
            return response.strip()
        chunks = response.split("```")
        if len(chunks) < 3:
            return response.strip()
        code = chunks[1]
        first_newline = code.find("\n")
        if first_newline >= 0 and code[:first_newline].strip() in {"python", "py"}:
            return code[first_newline + 1 :].strip()
        return code.strip()
