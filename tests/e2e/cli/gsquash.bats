#!/usr/bin/env bats

setup() {
    bats_load_library bats-support
    bats_load_library bats-assert
    bats_load_library bats-file

    # shellcheck disable=SC1091
    source "$BATS_TEST_DIRNAME/../../../roles/dotfiles/files/bash/.bash_aliases"

    local repo="$BATS_TEST_TMPDIR/repo"
    git init -b main "$repo" >/dev/null 2>&1
    cd "$repo" || return 1

    git config user.name "Test User"
    git config user.email "test@example.com"
    echo "Initial line" >base.txt
    git add base.txt
    git commit -m "feat(core): initial target commit" >/dev/null 2>&1
    BASE_HASH="$(git rev-parse HEAD)"
}

@test "given wip commits on top of BASE_HASH, when running gsquash with BASE_HASH, then they collapse into BASE_HASH preserving its message" {
    echo "wip 1" >wip1.txt
    git add wip1.txt
    git commit -m "wip: first batch" >/dev/null 2>&1

    echo "wip 2" >wip2.txt
    git add wip2.txt
    git commit -m "wip: second batch" >/dev/null 2>&1

    run gsquash -y "$BASE_HASH"

    assert_success
    run git log --format=%s
    assert_output "feat(core): initial target commit"
    assert_file_exists "wip1.txt"
    assert_file_exists "wip2.txt"
}

@test "given HEAD at the target commit, when running gsquash HEAD, then it reports nothing to squash" {
    run gsquash HEAD
    assert_success
    assert_output --partial "Nothing to squash: HEAD is already at target commit"
}

@test "given a feature branch with wip commits, when running gsquash with no arguments, then wip commits collapse into the first branch commit" {
    git checkout -b feat/test >/dev/null 2>&1

    echo "api" >api.txt
    git add api.txt
    git commit -m "feat(api): add validation" >/dev/null 2>&1

    echo "wip 1" >wip1.txt
    git add wip1.txt
    git commit -m "wip: first" >/dev/null 2>&1

    echo "wip 2" >wip2.txt
    git add wip2.txt
    git commit -m "wip: second" >/dev/null 2>&1

    run gsquash -y

    assert_success
    run git log --format=%s "${BASE_HASH}..HEAD"
    assert_output "feat(api): add validation"
    assert_file_exists "api.txt"
    assert_file_exists "wip1.txt"
    assert_file_exists "wip2.txt"
}

@test "given a branch rebased onto an advanced main with wip commits around the rebase, when running gsquash with no arguments, then all wip commits collapse preserving upstream changes" {
    git checkout -b feat/test >/dev/null 2>&1
    echo "api" >api.txt
    git add api.txt
    git commit -m "feat(api): add validation" >/dev/null 2>&1

    echo "wip 1" >wip1.txt
    git add wip1.txt
    git commit -m "wip: before rebase" >/dev/null 2>&1

    git checkout main >/dev/null 2>&1
    echo "upstream" >upstream.txt
    git add upstream.txt
    git commit -m "feat(main): upstream change" >/dev/null 2>&1

    git checkout feat/test >/dev/null 2>&1
    git rebase main >/dev/null 2>&1

    echo "wip 2" >wip2.txt
    git add wip2.txt
    git commit -m "wip: after rebase" >/dev/null 2>&1

    run gsquash -y

    assert_success
    run git log --format=%s main..HEAD
    assert_output "feat(api): add validation"
    assert_file_exists "upstream.txt"
    assert_file_exists "api.txt"
    assert_file_exists "wip1.txt"
    assert_file_exists "wip2.txt"
}

@test "given the -h flag, when running gsquash, then it prints usage and exits 0" {
    run gsquash -h
    assert_success
    assert_output --partial "Usage: gsquash [-y|--yes] [commit-hash]"
}

@test "given the --help flag, when running gsquash, then it prints usage and exits 0" {
    run gsquash --help
    assert_success
    assert_output --partial "Usage: gsquash [-y|--yes] [commit-hash]"
}

@test "given more than one argument, when running gsquash, then it fails with a usage error" {
    run gsquash HEAD HEAD
    assert_failure
    assert_output --partial "Usage: gsquash [-y|--yes] [commit-hash]"
}

@test "given an empty commit argument, when running gsquash, then it fails with a usage error" {
    run gsquash ""
    assert_failure
    assert_output --partial "Usage: gsquash [-y|--yes] [commit-hash]"
}

@test "given a branch with no commits ahead of base, when running gsquash, then it fails" {
    run gsquash
    assert_failure
    assert_output --partial "no commits on current branch ahead of"
}

@test "given a directory outside any git repository, when running gsquash, then it fails with a work-tree error" {
    cd "$BATS_TEST_TMPDIR" || return 1

    run gsquash HEAD

    assert_failure
    assert_output --partial "Error: not inside a git work tree"
}

@test "given an invalid commit hash, when running gsquash, then it fails with an invalid commit error" {
    run gsquash invalid_commit_hash_12345
    assert_failure
    assert_output --partial "Error: invalid commit 'invalid_commit_hash_12345'"
}

@test "given a target commit that is not an ancestor of HEAD, when running gsquash, then it fails with a non-ancestor error" {
    git checkout -b other-branch >/dev/null 2>&1
    git commit --allow-empty -m "feat: unrelated branch" >/dev/null 2>&1
    git checkout main >/dev/null 2>&1

    run gsquash other-branch

    assert_failure
    assert_output --partial "Error: commit 'other-branch' is not an ancestor of HEAD"
}

@test "given a dirty working tree, when running gsquash, then it fails requiring a clean working tree" {
    echo "dirty" >>base.txt

    run gsquash "$BASE_HASH"

    assert_failure
    assert_output --partial "Error: working tree is not clean; commit or stash changes first"
}

@test "given a merge commit between target and HEAD, when running gsquash, then it fails rejecting merge commits" {
    git checkout -b side-branch >/dev/null 2>&1
    git commit --allow-empty -m "feat: side branch commit" >/dev/null 2>&1
    git checkout main >/dev/null 2>&1
    git merge --no-ff side-branch -m "merge: side branch" >/dev/null 2>&1

    run gsquash "$BASE_HASH"

    assert_failure
    assert_output --partial "merge commits exist"
}

setup_origin_clone() {
    local bare="$BATS_TEST_TMPDIR/origin.git"
    local seed="$BATS_TEST_TMPDIR/seed"
    local work="$BATS_TEST_TMPDIR/work"

    git init --bare -b master "$bare" >/dev/null 2>&1
    git clone "$bare" "$seed" >/dev/null 2>&1
    git -C "$seed" config user.name "Test User"
    git -C "$seed" config user.email "test@example.com"
    echo "initial" >"$seed/base.txt"
    git -C "$seed" add base.txt
    git -C "$seed" commit -m "chore: initial master" >/dev/null 2>&1
    git -C "$seed" push -u origin master >/dev/null 2>&1

    git clone "$bare" "$work" >/dev/null 2>&1
    git -C "$work" config user.name "Test User"
    git -C "$work" config user.email "test@example.com"
    cd "$work" || return 1
}

@test "given stale local origin/master and master while remote origin has a merged commit, when running gsquash -y, then it fetches origin/master and collapses wip preserving the merged commit" {
    setup_origin_clone
    local seed="$BATS_TEST_TMPDIR/seed"
    echo "merged pr" >"$seed/pr.txt"
    git -C "$seed" add pr.txt
    git -C "$seed" commit -m "feat(pr): already merged" >/dev/null 2>&1
    git -C "$seed" push origin master >/dev/null 2>&1
    local merged_hash
    merged_hash="$(git -C "$seed" rev-parse HEAD)"

    git fetch --no-tags origin master:refs/heads/feat/next >/dev/null 2>&1
    git checkout feat/next >/dev/null 2>&1
    echo "feature" >next.txt
    git add next.txt
    git commit -m "feat(next): new work" >/dev/null 2>&1
    echo "wip" >wip.txt
    git add wip.txt
    git commit -m "wip: temp" >/dev/null 2>&1

    run gsquash -y

    assert_success
    run git rev-parse origin/master
    assert_output "$merged_hash"
    run git log --format=%s "${merged_hash}..HEAD"
    assert_output "feat(next): new work"
    assert_file_exists "pr.txt"
    assert_file_exists "next.txt"
    assert_file_exists "wip.txt"
}

@test "given stale origin/master while local master is ahead, when running gsquash -y, then it excludes local master and preserves its commit" {
    setup_origin_clone
    echo "local master" >local.txt
    git add local.txt
    git commit -m "feat(local): unpushed master commit" >/dev/null 2>&1
    local local_master_hash
    local_master_hash="$(git rev-parse HEAD)"

    git checkout -b feat/topic >/dev/null 2>&1
    echo "topic" >topic.txt
    git add topic.txt
    git commit -m "feat(topic): feature work" >/dev/null 2>&1
    echo "wip" >wip.txt
    git add wip.txt
    git commit -m "wip: temp" >/dev/null 2>&1

    run gsquash -y

    assert_success
    run git rev-parse master
    assert_output "$local_master_hash"
    run git log --format=%s "${local_master_hash}..HEAD"
    assert_output "feat(topic): feature work"
}

@test "given an unreachable origin remote, when running gsquash -y without arguments, then it fails loudly with a fetch error" {
    setup_origin_clone
    git checkout -b feat/offline >/dev/null 2>&1
    echo "offline" >offline.txt
    git add offline.txt
    git commit -m "feat(offline): work" >/dev/null 2>&1
    git remote set-url origin "$BATS_TEST_TMPDIR/missing-origin.git"

    run gsquash -y

    assert_failure
    assert_output --partial "Error: failed to fetch 'origin/master'"
}

@test "given an explicit commit hash already on origin/master, when running gsquash -y with that hash, then it refuses to rewrite remote base branch history" {
    setup_origin_clone
    local remote_hash
    remote_hash="$(git rev-parse origin/master)"
    git checkout -b feat/test >/dev/null 2>&1
    echo "wip" >wip.txt
    git add wip.txt
    git commit -m "wip: temp" >/dev/null 2>&1

    run gsquash -y "$remote_hash"

    assert_failure
    assert_output --partial "refusing to rewrite base branch history"
}

@test "given wip commits on top of BASE_HASH, when confirming interactively with y, then it displays target summary and squashes commits" {
    echo "wip 1" >wip1.txt
    git add wip1.txt
    git commit -m "wip: first" >/dev/null 2>&1
    local short_base
    short_base="$(git rev-parse --short "$BASE_HASH")"

    run gsquash "$BASE_HASH" <<<"y"

    assert_success
    assert_output --partial "Squash 1 commit(s) into ${short_base} feat(core): initial target commit? [y/N]"
    run git log --format=%s
    assert_output "feat(core): initial target commit"
    assert_file_exists "wip1.txt"
}

@test "given wip commits on top of BASE_HASH, when declining interactively with n, then it aborts and leaves HEAD unchanged" {
    echo "wip 1" >wip1.txt
    git add wip1.txt
    git commit -m "wip: first" >/dev/null 2>&1
    local before_head
    before_head="$(git rev-parse HEAD)"

    run gsquash "$BASE_HASH" <<<"n"

    assert_failure
    assert_output --partial "Aborted"
    run git rev-parse HEAD
    assert_output "$before_head"
}

@test "given wip commits on top of BASE_HASH, when pressing enter on confirmation prompt, then it aborts and leaves HEAD unchanged" {
    echo "wip 1" >wip1.txt
    git add wip1.txt
    git commit -m "wip: first" >/dev/null 2>&1
    local before_head
    before_head="$(git rev-parse HEAD)"

    run gsquash "$BASE_HASH" <<<""

    assert_failure
    assert_output --partial "Aborted"
    run git rev-parse HEAD
    assert_output "$before_head"
}

@test "given an unknown flag, when running gsquash, then it fails with a usage error" {
    run gsquash --unknown

    assert_failure
    assert_output --partial "Usage: gsquash [-y|--yes] [commit-hash]"
}
