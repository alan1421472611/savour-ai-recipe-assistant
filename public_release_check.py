"""Fail CI for any unreviewed tracked artifact in the public repository."""
import subprocess
from pathlib import Path

PUBLIC_FILES = frozenset({
    ".github/dependabot.yml", ".github/workflows/tests.yml", ".gitignore",
    ".streamlit/config.toml", ".streamlit/secrets.example.toml",
    "ACCEPTANCE_REPORT.md", "AUDIT_REPORT.md", "DATA_AUDIT_REPORT.md",
    "DATA_PIPELINE.md", "README.md", "SECURITY.md", "PUBLIC_CORPUS.md",
    "app.py", "data/audit.json", "data_pipeline.py", "generation.py",
    "recipe_corpus.py", "recipe_logic.py", "public_corpus.py",
    "public_release_check.py", "requirements.txt", "retrieval_eval.py",
    "tests/test_app_smoke.py", "tests/test_data_pipeline.py",
    "postgres_catalog.py", "tests/test_postgres_catalog.py",
    "tests/test_recipe_logic.py", "tests/test_public_isolation.py",
})


def check_inventory(paths):
    unknown = set(paths) - PUBLIC_FILES
    if unknown:
        raise ValueError("Unreviewed files in public release: " + ", ".join(sorted(unknown)))


def main():
    root = Path(__file__).resolve().parent
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
    check_inventory(path for path in paths if path)
    print("Public release inventory passed: no unreviewed tracked artifacts.")


if __name__ == "__main__":
    main()
