from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from minisweagent.audit.file_analyzer import FileIssue
from minisweagent.audit.repository_analyzer import ProjectSummary


@dataclass
class AuditReport:
    content: str
    issue_count: int


class ReportGenerator:
    def generate(self, summary: ProjectSummary, issues: list[FileIssue]) -> AuditReport:
        grouped = Counter(issue.severity.lower() for issue in issues)
        lines = [
            "================================",
            "AI Code Audit Report",
            "================================",
            "",
            f"语言: {summary.language}",
            f"框架: {summary.framework}",
            f"数据库: {summary.database}",
            "",
            f"扫描文件: {len(summary.files)}",
            f"发现问题: {len(issues)}",
            "",
            "--------------------------------",
            "",
            f"[高危] {grouped.get('high', 0)}",
            f"[中危] {grouped.get('medium', 0)}",
            f"[低危] {grouped.get('low', 0)}",
            "",
        ]
        for issue in issues[:100]:
            lines.extend(
                [
                    "--------------------------------",
                    f"文件: {issue.file}",
                    f"位置: {issue.line}",
                    f"级别: {issue.severity}",
                    f"类型: {issue.issue_type}",
                    f"问题: {issue.description}",
                    f"建议: {issue.suggestion or 'N/A'}",
                    "",
                ]
            )
        return AuditReport(content="\n".join(lines), issue_count=len(issues))

    def save(self, report: AuditReport, output: Path) -> Path:
        output.write_text(report.content, encoding="utf-8")
        return output
