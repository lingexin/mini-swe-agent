from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner

from minisweagent.run.mini import app


def test_audit_command_runs_and_prompts_for_fix(tmp_path: Path):
    project_dir = tmp_path / "proj"
    project_dir.mkdir()
    (project_dir / "a.py").write_text("print('x')\n", encoding="utf-8")

    class _Result:
        def __init__(self):
            self.report_path = project_dir / "report.txt"
            self.issues = []
            self.fixed_files = []

    class _Pipeline:
        def __init__(self, model_name: str):
            self.model_name = model_name
            self.auto_fixer = self

        def run(self, project_root: Path, report_path: Path, apply_fix: bool = False):
            del project_root, report_path, apply_fix
            return _Result()

        def apply(self, project_root: Path, issues: list):
            del project_root, issues
            return []

    with (
        patch("minisweagent.run.mini.configure_if_first_time"),
        patch("minisweagent.run.mini.AuditPipeline", _Pipeline),
    ):
        result = CliRunner().invoke(app, ["audit", str(project_dir), "--model", "openai/gpt-4o"])
    assert result.exit_code == 0
    assert "Audit report saved to" in result.stdout
    assert "No issues found." in result.stdout


def test_audit_command_applies_fix_after_confirmation(tmp_path: Path):
    project_dir = tmp_path / "proj2"
    project_dir.mkdir()
    (project_dir / "b.py").write_text("print('y')\n", encoding="utf-8")

    class _Issue:
        file = "b.py"
        line = 1
        issue_type = "logic"
        description = "x"
        suggestion = "y"

    class _Result:
        def __init__(self):
            self.report_path = project_dir / "report.txt"
            self.issues = [_Issue()]
            self.fixed_files = []

    class _Pipeline:
        def __init__(self, model_name: str):
            self.model_name = model_name
            self.auto_fixer = self
            self.apply_called = False

        def run(self, project_root: Path, report_path: Path, apply_fix: bool = False):
            del project_root, report_path, apply_fix
            return _Result()

        def apply(self, project_root: Path, issues: list):
            del project_root, issues
            self.apply_called = True
            return [project_dir / "b.py"]

    pipeline = _Pipeline("openai/gpt-4o")
    with (
        patch("minisweagent.run.mini.configure_if_first_time"),
        patch("minisweagent.run.mini.AuditPipeline", return_value=pipeline),
    ):
        result = CliRunner().invoke(app, ["audit", str(project_dir), "--model", "openai/gpt-4o"], input="y\n")
    assert result.exit_code == 0
    assert "Auto-fix finished." in result.stdout
    assert pipeline.apply_called is True
