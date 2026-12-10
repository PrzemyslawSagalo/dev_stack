# shellcheck shell=bash
# dotfiles
alias ddu='bash -c "$(curl -fsSL https://raw.githubusercontent.com/PrzemyslawSagalo/dev_stack/main/bootstrap.sh)"'

# Git
alias gs='git status'
alias gcb='git branch --show-current'
alias gpcb='git push origin $(gcb)'
alias gacw='git commit -am wip'
alias gdcb='git pull origin $(gcb)' # git download (pull) current branch
alias gl='git log'
alias geb='export cb=$(gcb)'
alias lg='lazygit'

gsquash() {
    local auto_yes=0
    local commit_arg=""

    while [ "$#" -gt 0 ]; do
        case "$1" in
            -h | --help)
                echo "Usage: gsquash [-y|--yes] [commit-hash]"
                echo "Collapse all commits after <commit-hash> (default: first commit on branch) into it, preserving its commit message."
                return 0
                ;;
            -y | --yes)
                auto_yes=1
                ;;
            -* | "")
                echo "Usage: gsquash [-y|--yes] [commit-hash]" >&2
                return 1
                ;;
            *)
                if [ -n "$commit_arg" ]; then
                    echo "Usage: gsquash [-y|--yes] [commit-hash]" >&2
                    return 1
                fi
                commit_arg="$1"
                ;;
        esac
        shift
    done

    if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        echo "Error: not inside a git work tree" >&2
        return 1
    fi

    if [ -n "$(git status --porcelain)" ]; then
        echo "Error: working tree is not clean; commit or stash changes first" >&2
        return 1
    fi

    local target=""
    if [ -n "$commit_arg" ]; then
        target="$(git rev-parse --verify --quiet "${commit_arg}^{commit}")" || {
            echo "Error: invalid commit '$commit_arg'" >&2
            return 1
        }

        if ! git merge-base --is-ancestor "$target" HEAD; then
            echo "Error: commit '$commit_arg' is not an ancestor of HEAD" >&2
            return 1
        fi

        local ref
        for ref in origin/main origin/master origin/HEAD; do
            if git rev-parse --verify --quiet "${ref}^{commit}" >/dev/null &&
                git merge-base --is-ancestor "$target" "$ref"; then
                echo "Error: commit '$commit_arg' is already on '$ref'; refusing to rewrite base branch history" >&2
                return 1
            fi
        done
    else
        local origin_head=""
        local -a fetch_branches=()
        local branch
        if origin_head="$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD)"; then
            fetch_branches+=("${origin_head#origin/}")
        else
            for branch in main master; do
                if git rev-parse --verify --quiet "refs/remotes/origin/${branch}^{commit}" >/dev/null; then
                    fetch_branches+=("$branch")
                fi
            done
        fi

        if git remote get-url origin >/dev/null 2>&1; then
            for branch in "${fetch_branches[@]}"; do
                if ! git fetch --quiet origin "$branch"; then
                    echo "Error: failed to fetch 'origin/$branch'; check network or pass <commit-hash> explicitly" >&2
                    return 1
                fi
            done
        fi

        local -a base_candidates=(origin/HEAD origin/main origin/master main master)
        if [ -n "$origin_head" ]; then
            local local_head_branch="${origin_head#origin/}"
            if [ -n "$local_head_branch" ] && [ "$local_head_branch" != "main" ] && [ "$local_head_branch" != "master" ]; then
                base_candidates+=("$local_head_branch")
            fi
        fi

        local -a base_refs=()
        local candidate
        for candidate in "${base_candidates[@]}"; do
            if git rev-parse --verify --quiet "${candidate}^{commit}" >/dev/null; then
                base_refs+=("$candidate")
            fi
        done

        if [ "${#base_refs[@]}" -eq 0 ]; then
            echo "Error: could not determine base branch (main/master); specify <commit-hash> explicitly" >&2
            return 1
        fi

        target="$(git rev-list HEAD --not "${base_refs[@]}" | tail -n 1)"
        if [ -z "$target" ]; then
            echo "Error: no commits on current branch ahead of base branch (${base_refs[*]})" >&2
            return 1
        fi
    fi

    if [ "$(git rev-list --merges --count "${target}..HEAD")" -gt 0 ]; then
        echo "Error: merge commits exist between '${commit_arg:-$target}' and HEAD; rebase onto main first" >&2
        return 1
    fi

    if [ "$target" = "$(git rev-parse HEAD)" ]; then
        echo "Nothing to squash: HEAD is already at target commit"
        return 0
    fi

    if [ "$auto_yes" -eq 0 ]; then
        local count
        local target_summary
        count="$(git rev-list --count "${target}..HEAD")"
        target_summary="$(git log -1 --format='%h %s' "$target")"
        printf 'Squash %s commit(s) into %s? [y/N] ' "$count" "$target_summary"
        local reply=""
        if ! read -r reply; then
            echo ""
        fi
        case "${reply,,}" in
            y | yes) ;;
            *)
                echo "Aborted"
                return 1
                ;;
        esac
    fi

    git reset --soft "$target" && git commit --amend --no-edit
}

# Tmux
alias tnwc='tmux new-window -c $(pwd)'

# Python
alias init-env='copier copy ~/.config/dev_stack/templates/envrc .'
alias init-dap='copier copy ~/.config/dev_stack/templates/dap-python .'
alias pyinit='init-env && init-dap'
alias pyreset='rm -rf .direnv && direnv allow && direnv reload'
## Tests
alias ptcr='coverage report -m'

# NeoVim
alias nv='nvim .'

# Google Anty Gravity
alias agyyolo='agy --dangerously-skip-permissions'
