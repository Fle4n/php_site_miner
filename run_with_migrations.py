#!/usr/bin/env python
"""
Utility script to run Django migrations and start the dev server in one step.

Usage:
    python run_with_migrations.py
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = ROOT_DIR / "newsite"
MANAGE_PY = PROJECT_DIR / "manage.py"


def get_python_executable() -> Path:
    """
    Attempt to use the virtualenv interpreter if it exists, otherwise fall back
    to the current Python executable.
    """
    if os.name == "nt":
        candidate = ROOT_DIR / "venv" / "Scripts" / "python.exe"
    else:
        candidate = ROOT_DIR / "venv" / "bin" / "python"

    return candidate if candidate.exists() else Path(sys.executable)


def run_step(command: list[str]) -> None:
    """Run a subprocess step and stream output in real time."""
    printable = " ".join(command)
    print(f"\n>>> {printable}")
    subprocess.run(command, cwd=PROJECT_DIR, check=True)


def main() -> None:
    if not MANAGE_PY.exists():
        raise FileNotFoundError(f"Не найден {MANAGE_PY}")

    python_exe = str(get_python_executable())

    # Apply outstanding migrations before starting the server.
    run_step([python_exe, str(MANAGE_PY), "makemigrations"])
    run_step([python_exe, str(MANAGE_PY), "migrate"])

    # Start the development server (blocks until interrupted).
    run_step([python_exe, str(MANAGE_PY), "runserver"])


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)


