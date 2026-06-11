from dataclasses import dataclass
from pathlib import Path

from minisweagent.audit.file_analyzer import FileIssue
from minisweagent.audit.llm import AuditLLM


@dataclass
class DependencyResult:
    call_edges: list[tuple[str, str]]
    cross_file_issues: list[FileIssue]


class DependencyAnalyzer:
    PROMPT_TEMPLATE = """以下是项目函数调用关系（简化）：
{call_graph}

请分析是否存在跨文件逻辑缺陷，仅输出JSON数组，字段与下例一致：
[
  {{
    "file": "src/a.py",
    "line": 1,
    "severity": "high|medium|low",
    "type": "cross_file_logic",
    "description": "描述",
    "suggestion": "建议"
  }}
]
"""

    def __init__(self, model: AuditLLM):
        self.model = model

    def analyze(self, files: list[Path], file_issues: list[FileIssue]) -> DependencyResult:
        edges = self._build_edges(files)
        if not edges:
            return DependencyResult(call_edges=[], cross_file_issues=[])
        prompt = self.PROMPT_TEMPLATE.format(call_graph="\n".join(f"{a} -> {b}" for a, b in edges[:300]))
        issues = self._parse_cross_file_issues(self.model.query(prompt), file_issues)
        return DependencyResult(call_edges=edges, cross_file_issues=issues)

    def _build_edges(self, files: list[Path]) -> list[tuple[str, str]]:
        module_names = {f.stem for f in files}
        edges: set[tuple[str, str]] = set()
        for file in files:
            text = file.read_text(encoding="utf-8", errors="ignore")
            for line in text.splitlines():
                line = line.strip()
                if line.startswith("from ") and " import " in line:
                    target = line.split()[1].split(".")[0]
                elif line.startswith("import "):
                    target = line.split()[1].split(".")[0]
                else:
                    continue
                if target in module_names and target != file.stem:
                    edges.add((file.stem, target))
        return sorted(edges)

    def _parse_cross_file_issues(self, raw: str, file_issues: list[FileIssue]) -> list[FileIssue]:
        del file_issues
        from minisweagent.audit.file_analyzer import FileAnalyzer

        return FileAnalyzer(self.model)._parse_issues(Path("."), raw)
