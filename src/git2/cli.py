from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

GIT_EXECUTABLE = os.environ.get("GIT2_GIT_BIN", "git")


class Git2Error(RuntimeError):
    """Raised when git2 cannot complete the requested action."""


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "branch2":
        try:
            return handle_branch2(args[1:])
        except Git2Error as exc:
            print(f"git2: {exc}", file=sys.stderr)
            return 1
    return delegate_to_git(args)


def delegate_to_git(args: list[str]) -> int:
    completed = subprocess.run([GIT_EXECUTABLE, *args], check=False)
    return completed.returncode


def handle_branch2(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="git2 branch2",
        description="Mirror a branch worktree into or out of .git/branch2/<name>.",
    )
    parser.add_argument("branch", help="Existing Git branch to mirror.")
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Refresh .git/branch2/<branch> from the branch worktree.",
    )
    parser.add_argument(
        "--sync",
        action="store_true",
        help="Sync .git/branch2/<branch> back into the branch worktree.",
    )
    parsed = parser.parse_args(argv)

    if parsed.fetch == parsed.sync:
        raise Git2Error("choose exactly one of --fetch or --sync")

    repo_root = git_path("rev-parse", "--show-toplevel")
    git_dir = git_path("rev-parse", "--absolute-git-dir")
    ensure_valid_branch(parsed.branch)
    ensure_branch_exists(parsed.branch)
    checkout_branch(parsed.branch)

    snapshot_root = git_dir / "branch2" / parsed.branch
    if parsed.fetch:
        refresh_snapshot(repo_root, snapshot_root)
    else:
        sync_snapshot(snapshot_root, repo_root)
    return 0


def git_path(*args: str) -> Path:
    return Path(run_git(*args, capture_output=True).strip())


def run_git(*args: str, capture_output: bool = False) -> str:
    completed = subprocess.run(
        [GIT_EXECUTABLE, *args],
        check=False,
        text=True,
        capture_output=capture_output,
    )
    if completed.returncode != 0:
        message = completed.stderr.strip() or completed.stdout.strip() or "git failed"
        raise Git2Error(message)
    if capture_output:
        return completed.stdout
    return ""


def ensure_valid_branch(branch: str) -> None:
    run_git("check-ref-format", "--branch", branch)


def ensure_branch_exists(branch: str) -> None:
    run_git("show-ref", "--verify", f"refs/heads/{branch}")


def checkout_branch(branch: str) -> None:
    current_branch = run_git("branch", "--show-current", capture_output=True).strip()
    if current_branch != branch:
        ensure_clean_worktree("branch switch")
        run_git("switch", branch)
    if run_git("branch", "--show-current", capture_output=True).strip() != branch:
        raise Git2Error(f"did not end up on branch '{branch}'")


def ensure_clean_worktree(reason: str) -> None:
    status = run_git(
        "status",
        "--porcelain=v1",
        "--untracked-files=no",
        capture_output=True,
    )
    if status.strip():
        raise Git2Error(f"{reason} requires a clean tracked worktree")


def refresh_snapshot(repo_root: Path, snapshot_root: Path) -> None:
    if snapshot_root.exists():
        remove_path(snapshot_root)
    snapshot_root.mkdir(parents=True, exist_ok=True)
    copy_tree(repo_root, snapshot_root, skip_git=True)


def sync_snapshot(snapshot_root: Path, repo_root: Path) -> None:
    if not snapshot_root.is_dir():
        raise Git2Error(f"branch2 source '{snapshot_root}' does not exist")
    ensure_clean_worktree("branch2 sync")
    prune_missing_paths(snapshot_root, repo_root)
    copy_tree(snapshot_root, repo_root, skip_git=False)


def prune_missing_paths(snapshot_root: Path, repo_root: Path) -> None:
    for relative_path, source_path in list_relative_paths(repo_root, skip_git=True):
        if not (snapshot_root / relative_path).exists() and not (snapshot_root / relative_path).is_symlink():
            remove_path(source_path)


def copy_tree(src_root: Path, dst_root: Path, skip_git: bool) -> None:
    for relative_path, src_path in list_relative_paths(src_root, skip_git=skip_git):
        dst_path = dst_root / relative_path
        if src_path.is_symlink():
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            remove_path(dst_path)
            dst_path.symlink_to(os.readlink(src_path))
            continue
        if src_path.is_dir():
            dst_path.mkdir(parents=True, exist_ok=True)
            continue
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        remove_path(dst_path)
        shutil.copy2(src_path, dst_path)


def list_relative_paths(root: Path, skip_git: bool) -> list[tuple[Path, Path]]:
    entries: list[tuple[Path, Path]] = []
    for current_root, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current_root)
        relative_dir = current_path.relative_to(root)
        if skip_git:
            dirnames[:] = [name for name in dirnames if name != ".git"]
        dirnames.sort()
        filenames.sort()
        if relative_dir != Path("."):
            entries.append((relative_dir, current_path))
        for dirname in dirnames:
            dir_path = current_path / dirname
            rel_path = dir_path.relative_to(root)
            if dir_path.is_symlink():
                entries.append((rel_path, dir_path))
        for filename in filenames:
            file_path = current_path / filename
            rel_path = file_path.relative_to(root)
            entries.append((rel_path, file_path))
    entries.sort(key=lambda item: (len(item[0].parts), str(item[0])))
    return entries


def remove_path(path: Path) -> None:
    if not path.exists() and not path.is_symlink():
        return
    if path.is_symlink() or path.is_file():
        path.unlink()
        return
    shutil.rmtree(path)


if __name__ == "__main__":
    raise SystemExit(main())
