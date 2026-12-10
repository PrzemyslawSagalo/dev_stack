#!/usr/bin/env bats

setup() {
    bats_load_library bats-support
    bats_load_library bats-assert
    bats_load_library bats-file

    unset TMUX
    export TMUX_SOCKET="$BATS_TEST_TMPDIR/tmux.sock"
    tmux -S "$TMUX_SOCKET" -f "$HOME/.tmux.conf" new-session -d -s e2e
}

teardown() {
    tmux -S "$TMUX_SOCKET" kill-server
}

@test "given deployed tmux config, when starting a tmux server, then tmux-resurrect binds save and restore keys" {
    run tmux -S "$TMUX_SOCKET" list-keys -T prefix C-s
    assert_success
    assert_output --partial "/usr/local/share/tmux-plugins/tmux-resurrect/scripts/save.sh"

    run tmux -S "$TMUX_SOCKET" list-keys -T prefix C-r
    assert_success
    assert_output --partial "/usr/local/share/tmux-plugins/tmux-resurrect/scripts/restore.sh"
}

@test "given deployed tmux config, when starting a tmux server, then tmux-continuum enables auto-restore" {
    run tmux -S "$TMUX_SOCKET" show-option -gqv @continuum-restore
    assert_success
    assert_output "on"
}
