#!/usr/bin/env bats

setup() {
    bats_load_library bats-support
    bats_load_library bats-assert
    bats_load_library bats-file

    REPO_DIR="$(cd "$BATS_TEST_DIRNAME/../.." && pwd)"
    ALIASES_FILE="$REPO_DIR/roles/dotfiles/files/bash/.bash_aliases"
    FAKE_HOME="$BATS_TEST_TMPDIR/home"
    mkdir -p "$FAKE_HOME/.config/opencode/profiles/agy-copilot"
    echo '{}' >"$FAKE_HOME/.config/opencode/profiles/agy-copilot/opencode.json"
}

@test "given OPENCODE_CONFIG_DIR is set, when running ocp with no arguments, then OPENCODE_CONFIG_DIR is unset" {
    # shellcheck disable=SC2016
    run env HOME="$FAKE_HOME" OPENCODE_CONFIG_DIR="$FAKE_HOME/.config/opencode/profiles/agy-copilot" bash -c 'source "$1" && ocp && printf "%s" "${OPENCODE_CONFIG_DIR:-UNSET}"' _ "$ALIASES_FILE"
    assert_success
    assert_output "UNSET"
}

@test "given OPENCODE_CONFIG_DIR is set, when running ocp with an unknown profile, then it fails and clears OPENCODE_CONFIG_DIR" {
    # shellcheck disable=SC2016
    run env HOME="$FAKE_HOME" OPENCODE_CONFIG_DIR="$FAKE_HOME/.config/opencode/profiles/agy-copilot" bash -c 'source "$1" && { ocp unknown-profile; rc=$?; printf "DIR=%s\n" "${OPENCODE_CONFIG_DIR:-UNSET}"; exit "$rc"; }' _ "$ALIASES_FILE"
    assert_failure
    assert_output --partial "Error:"
    assert_output --partial "DIR=UNSET"
}

@test "given an empty profile directory without opencode.json, when running ocp, then it fails and clears OPENCODE_CONFIG_DIR" {
    mkdir -p "$FAKE_HOME/.config/opencode/profiles/empty-profile"

    # shellcheck disable=SC2016
    run env HOME="$FAKE_HOME" OPENCODE_CONFIG_DIR="$FAKE_HOME/.config/opencode/profiles/agy-copilot" bash -c 'source "$1" && { ocp empty-profile; rc=$?; printf "DIR=%s\n" "${OPENCODE_CONFIG_DIR:-UNSET}"; exit "$rc"; }' _ "$ALIASES_FILE"
    assert_failure
    assert_output --partial "Error:"
    assert_output --partial "DIR=UNSET"
}

@test "given a path traversal argument, when running ocp, then it fails and clears OPENCODE_CONFIG_DIR" {
    # shellcheck disable=SC2016
    run env HOME="$FAKE_HOME" OPENCODE_CONFIG_DIR="$FAKE_HOME/.config/opencode/profiles/agy-copilot" bash -c 'source "$1" && { ocp ../escape; rc=$?; printf "DIR=%s\n" "${OPENCODE_CONFIG_DIR:-UNSET}"; exit "$rc"; }' _ "$ALIASES_FILE"
    assert_failure
    assert_output --partial "Error:"
    assert_output --partial "DIR=UNSET"
}
