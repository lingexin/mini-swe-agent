from dataclasses import dataclass
from pathlib import Path

from minisweagent.audit.auto_fixer import AutoFixer
from minisweagent.audit.dependency_analyzer import DependencyAnalyzer
from minisweagent.audit.file_analyzer import FileIssue
from minisweagent.audit.file_analyzer import FileAnalyzer
from minisweagent.audit.llm import AuditLLM
from minisweagent.audit.report_generator import ReportGenerator
from minisweagent.audit.repository_analyzer import RepositoryAnalyzer


@dataclass
class AuditResult:
    report_path: Path
    issues: list[FileIssue]
    fixed_files: list[Path]


class AuditPipeline:
    def __init__(self, model_name: str, model_kwargs: dict | None = None):
        self.model = AuditLLM(model_name=model_name, model_kwargs=model_kwargs)
        self.repository_analyzer = RepositoryAnalyzer()
        self.file_analyzer = FileAnalyzer(self.model)
        self.dependency_analyzer = DependencyAnalyzer(self.model)
        self.report_generator = ReportGenerator()
        self.auto_fixer = AutoFixer(self.model)

    def run(self, project_root: Path, report_path: Path, apply_fix: bool = False) -> AuditResult:
        summary = self.repository_analyzer.scan(project_root)
        file_issues: list[FileIssue] = []
        for file_path in summary.files:
            file_issues.extend(self.file_analyzer.analyze(file_path))
        dep_result = self.dependency_analyzer.analyze(summary.files, file_issues)
        issues = file_issues + dep_result.cross_file_issues
        report = self.report_generator.generate(summary, issues)
        saved_report_path = self.report_generator.save(report, report_path)
        fixed_files: list[Path] = []
        if apply_fix and issues:
            fixed_files = self.auto_fixer.apply(project_root, issues)
        return AuditResult(report_path=saved_report_path, issues=issues, fixed_files=fixed_files)
