from dataclasses import dataclass
from pathlib import Path


@dataclass
class ProjectSummary:
    language: str
    framework: str
    database: str
    modules: list[str]
    files: list[Path]


class RepositoryAnalyzer:
    CODE_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".java", ".go", ".rb", ".php", ".rs", ".cpp", ".c", ".cs"}
    SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", "dist", "build", ".mypy_cache", ".ruff_cache"}

    def scan(self, root: Path) -> ProjectSummary:
        files = [p for p in root.rglob("*") if p.is_file() and p.suffix in self.CODE_SUFFIXES and not self._in_skip_dir(p, root)]
        language = self._guess_language(files)
        return ProjectSummary(
            language=language,
            framework=self._guess_framework(files),
            database=self._guess_database(files),
            modules=self._guess_modules(files, root),
            files=files,
        )

    def _in_skip_dir(self, path: Path, root: Path) -> bool:
        return any(part in self.SKIP_DIRS for part in path.relative_to(root).parts)

    def _guess_language(self, files: list[Path]) -> str:
        if any(p.suffix == ".py" for p in files):
            return "Python"
        if any(p.suffix in {".ts", ".tsx"} for p in files):
            return "TypeScript"
        if any(p.suffix == ".js" for p in files):
            return "JavaScript"
        return "Unknown"

    def _guess_framework(self, files: list[Path]) -> str:
        names = {p.name.lower() for p in files}
        if "manage.py" in names:
            return "Django"
        if any("fastapi" in p.name.lower() for p in files):
            return "FastAPI"
        if any("flask" in p.name.lower() for p in files):
            return "Flask"
        if any("pyproject.toml" == p.name for p in files):
            return "Python Project"
        return "Unknown"

    def _guess_database(self, files: list[Path]) -> str:
        joined = " ".join(p.as_posix().lower() for p in files)
        if "postgres" in joined or "psycopg" in joined:
            return "PostgreSQL"
        if "mysql" in joined:
            return "MySQL"
        if "sqlite" in joined:
            return "SQLite"
        return "Unknown"

    def _guess_modules(self, files: list[Path], root: Path) -> list[str]:
        modules = sorted({p.relative_to(root).parts[0] for p in files if len(p.relative_to(root).parts) > 1})
        return modules[:12]
