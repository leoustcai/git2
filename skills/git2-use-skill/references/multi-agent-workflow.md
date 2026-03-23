# Multi-Agent Workflow

Use this pattern when multiple agents need a stable filesystem snapshot for the
same branch.

## Basic loop

1. Start from a clean tracked worktree on the repo.
2. Refresh the snapshot:

```bash
git2 branch2 feature-x --fetch
```

3. Let other tooling or agents read or update `.git/branch2/feature-x`.
4. Before syncing back, make sure the tracked worktree is clean again.
5. Apply the snapshot back into the branch worktree:

```bash
git2 branch2 feature-x --sync
```

6. Review the resulting diff:

```bash
git diff --stat
git diff
```

7. Run tests, then commit on `main` or the intended branch.

## What `--fetch` actually does

- validates the branch name
- confirms the branch exists
- switches to that branch if needed
- rebuilds `.git/branch2/<branch>` from the branch worktree
- copies tracked and untracked files except `.git`

Use it when you need the latest branch contents mirrored into the snapshot
directory.

## What `--sync` actually does

- validates the branch name
- confirms the branch exists
- switches to that branch if needed
- requires a clean tracked worktree
- deletes paths in the worktree that are missing from the snapshot
- copies snapshot contents back into the worktree

Use it only when the snapshot is the intended next filesystem state.

## Failure cases to watch

- Dirty tracked files: `git2` will refuse branch switching or syncing.
- Missing branch: create the branch first with normal Git.
- Missing snapshot: run `--fetch` before `--sync`.
- Surprise deletions: `--sync` prunes files that no longer exist in the
  snapshot, so inspect `.git/branch2/<branch>` before applying it.

## Recommended stance

- Keep normal Git operations boring and standard.
- Use `git2 branch2` only for the snapshot handoff.
- Prefer `main` in personal repos unless there is a specific reason to branch.
