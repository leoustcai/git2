# git2

`git2` is now a small Python CLI that wraps the system `git` binary and keeps
only one custom surface: `git2 branch2`.

## Why this shape

Carrying a full Git fork just to add one experimental workflow is too heavy.
The wrapper model is simpler:

- normal commands pass straight through to the system `git`
- only `git2 branch2 --fetch` and `git2 branch2 --sync` are custom
- packaging becomes a normal Python release instead of a rebuilt Git fork

That sharply lowers maintenance cost while preserving a familiar CLI shape.

## Install

```sh
python3 -m pip install .
```

For local development:

```sh
python3 -m pip install -e .[dev]
```

## Usage

All non-`branch2` commands delegate to the system `git`:

```sh
git2 status
git2 log --oneline -5
```

The custom workflow mirrors a branch worktree into or out of
`.git/branch2/<branch>`:

```sh
git2 branch2 my-branch --fetch
git2 branch2 my-branch --sync
```

`--fetch` switches to the target branch, then refreshes
`.git/branch2/<branch>` from the current worktree, including untracked files
and excluding `.git`.

`--sync` switches to the target branch, requires a clean tracked worktree, then
mirrors `.git/branch2/<branch>` back into the branch worktree.

## Tests

```sh
python3 -m pytest
```

## Repo shape

This repository only keeps the Python package, tests, packaging metadata, and
automation needed for the wrapper model. The earlier embedded Git source tree
has been removed.
