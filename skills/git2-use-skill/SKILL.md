---
name: git2-use-skill
description: Use when working in a Git repo that uses the git2 wrapper for multi-agent workspace management, especially when creating or refreshing branch snapshots with `git2 branch2 <branch> --fetch` and syncing them back with `--sync`.
---

# git2 Use Skill

Use this skill when a repo uses the `git2` CLI wrapper and the task involves
branch snapshot workflows for agent coordination.

## What `git2` does

- `git2 <anything except branch2>` delegates directly to the system `git`
- `git2 branch2 <branch> --fetch` refreshes `.git/branch2/<branch>` from the
  target branch worktree
- `git2 branch2 <branch> --sync` mirrors `.git/branch2/<branch>` back into the
  target branch worktree

## When to use it

Use `git2 branch2` when you want a file snapshot under `.git/branch2/<branch>`
that an agent can read, compare, or update without inventing a second Git
implementation.

Do not use it as a replacement for normal Git history operations. Commits,
branching, rebasing, and pushes should still happen through normal Git
commands, either via `git` or delegated `git2`.

## Operating rules

- Run commands from inside the target Git repo.
- Confirm the target branch already exists before calling `branch2`.
- Keep the tracked worktree clean before any branch switch or `--sync`.
- Treat `.git/branch2/<branch>` as a mirror cache, not as the source of truth.
- After `--sync`, inspect the worktree diff before committing.

## Quick commands

```bash
git2 status
git2 branch2 feature-x --fetch
git2 branch2 feature-x --sync
```

## Workflow reference

For the practical multi-agent loop, read
`references/multi-agent-workflow.md`.
