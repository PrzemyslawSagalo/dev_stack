# Git Cheat Sheet & Workflows

Practical reference for workspace cleanup, safe reverts on shared branches, rebasing vs merging, and worktrees.

## Cleaning Untracked Files (`git clean`)

Preview before removing untracked files and directories from the working tree:

```bash
# Dry-run: list untracked files and directories that would be removed
git clean -n -d

# Interactively select untracked files and directories to remove (or -f -d to force)
git clean -i -d
```

## Safely Undoing Commits on a Shared Branch

Avoid rewriting shared history on collaborative branches. Revert via a dedicated branch instead:

```bash
# 1. Branch from up-to-date main
git checkout main
git pull origin main
git checkout -b fix/revert-accidental-commits

# 2. Revert target commits in reverse chronological order
git revert <commit-hash-1>
git revert <commit-hash-2>

# If reverting a merge commit, specify the mainline parent (typically 1)
git revert -m 1 <merge-commit-hash>
```

If conflicts occur during a revert, resolve markers (`<<<<<<<`, `=======`, `>>>>>>>`), then continue or abort:

```bash
git add <resolved-file>
git revert --continue
# Or abort and restore pre-revert state:
git revert --abort
```

Combine multiple revert commits into one atomic commit before opening a PR:

```bash
git rebase -i HEAD~3   # keep first as 'pick', mark subsequent commits 's' (squash)
```

Restore a single file to its state from a specific commit without reverting the rest of the commit:

```bash
git restore --source <commit-hash> -- <file-path>
```

## Branch Synchronization (Rebase vs Merge)

### Upstream Rebase

```bash
git fetch origin
git rebase origin/main

# After resolving any conflicts:
git rebase --continue
# Or abort cleanly:
git rebase --abort
```

### Pull Strategies

```bash
# Replay local commits on top of upstream (linear history)
git pull --rebase

# Create an explicit merge commit
git pull --no-rebase
```

## Git Worktree

Check out multiple branches simultaneously in separate directories backed by one repository:

```bash
# Create a bare repository clone
git clone --bare <repository-url> .bare

# Check out an existing branch or create a new branch in its own directory
git worktree add <path> <branch>
git worktree add <path> -b <new-branch> <base-branch>

# List and remove completed worktrees
git worktree list
git worktree remove <path>
```

## Log Inspection & Tag Cleanup

```bash
# Compact branch graph views
git log --graph --pretty=oneline
git log --graph --decorate --all --oneline
git log --no-notes

# Delete local and remote tags
git tag -d <tag-name>
git push origin --delete <tag-name>
```
