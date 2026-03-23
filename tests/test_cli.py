from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ENV = {
    **os.environ,
    "PYTHONPATH": str(ROOT / "src"),
}


def run_git2(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "git2.cli", *args],
        cwd=repo,
        env=ENV,
        text=True,
        capture_output=True,
        check=check,
    )


def run_git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        text=True,
        capture_output=True,
        check=check,
    )


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def init_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    run_git(repo, "init", "-b", "main")
    run_git(repo, "config", "user.name", "Test User")
    run_git(repo, "config", "user.email", "test@example.com")
    write(repo / "tracked", "tracked\n")
    run_git(repo, "add", "tracked")
    run_git(repo, "commit", "-m", "initial")
    run_git(repo, "branch", "dev")
    return repo


def test_non_branch2_commands_delegate_to_git(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    result = run_git2(repo, "rev-parse", "--abbrev-ref", "HEAD")
    assert result.stdout.strip() == "main"


def test_branch2_fetch_creates_snapshot_from_target_branch(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    write(repo / "untracked.txt", "untracked\n")
    write(repo / "dir" / "nested.txt", "nested\n")

    run_git2(repo, "branch2", "dev", "--fetch")

    git_dir = Path(run_git(repo, "rev-parse", "--absolute-git-dir").stdout.strip())
    snapshot = git_dir / "branch2" / "dev"
    assert run_git(repo, "branch", "--show-current").stdout.strip() == "dev"
    assert (snapshot / "tracked").read_text(encoding="utf-8") == "tracked\n"
    assert (snapshot / "untracked.txt").read_text(encoding="utf-8") == "untracked\n"
    assert (snapshot / "dir" / "nested.txt").read_text(encoding="utf-8") == "nested\n"
    assert not (snapshot / ".git").exists()


def test_branch2_sync_mirrors_snapshot_back_into_worktree(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    write(repo / "untracked.txt", "untracked\n")
    run_git2(repo, "branch2", "dev", "--fetch")

    git_dir = Path(run_git(repo, "rev-parse", "--absolute-git-dir").stdout.strip())
    snapshot = git_dir / "branch2" / "dev"
    write(snapshot / "tracked", "branch2\n")
    (snapshot / "untracked.txt").unlink()
    write(snapshot / "added.txt", "added\n")

    run_git(repo, "switch", "main")
    run_git2(repo, "branch2", "dev", "--sync")

    assert run_git(repo, "branch", "--show-current").stdout.strip() == "dev"
    assert (repo / "tracked").read_text(encoding="utf-8") == "branch2\n"
    assert not (repo / "untracked.txt").exists()
    assert (repo / "added.txt").read_text(encoding="utf-8") == "added\n"


def test_branch2_fetch_rebuilds_existing_snapshot(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    run_git2(repo, "branch2", "dev", "--fetch")

    git_dir = Path(run_git(repo, "rev-parse", "--absolute-git-dir").stdout.strip())
    snapshot = git_dir / "branch2" / "dev"
    write(snapshot / "extra.txt", "extra\n")

    write(repo / "tracked", "dev-refresh\n")
    run_git(repo, "commit", "-am", "dev refresh")
    run_git(repo, "switch", "main")
    run_git2(repo, "branch2", "dev", "--fetch")

    assert (snapshot / "tracked").read_text(encoding="utf-8") == "dev-refresh\n"
    assert not (snapshot / "extra.txt").exists()


def test_branch2_requires_clean_worktree_for_switch(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    run_git(repo, "switch", "main")
    write(repo / "tracked", "dirty\n")

    result = run_git2(repo, "branch2", "dev", "--sync", check=False)

    assert result.returncode == 1
    assert "clean tracked worktree" in result.stderr
