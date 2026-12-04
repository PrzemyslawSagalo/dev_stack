#!/usr/bin/env bats

setup() {
    bats_load_library bats-support
    bats_load_library bats-assert
    bats_load_library bats-file

    if [ -f "$HOME/.profile" ]; then
        # shellcheck disable=SC1090,SC1091
        source "$HOME/.profile" 2>/dev/null || true
    fi
}

@test "given base opencode config without OPENCODE_CONFIG_DIR, when listing models with ANTHROPIC_API_KEY, then anthropic models are blocked" {
    run env -u OPENCODE_CONFIG_DIR -u OPENCODE_CONFIG ANTHROPIC_API_KEY=dummy-test-key opencode models
    assert_success
    refute_output --partial "anthropic/"
}

@test "given agy-copilot OPENCODE_CONFIG_DIR, when listing models with ANTHROPIC_API_KEY, then anthropic models are available" {
    run env OPENCODE_CONFIG_DIR="$HOME/.config/opencode/profiles/agy-copilot" ANTHROPIC_API_KEY=dummy-test-key opencode models
    assert_success
    assert_output --partial "anthropic/"
}

@test "given agy-copilot OPENCODE_CONFIG_DIR, when inspecting build agent permissions, then agy print and models are allowed before dangerous skip permissions is denied" {
    run bash -c '
        OPENCODE_CONFIG_DIR="$HOME/.config/opencode/profiles/agy-copilot" opencode debug agents --standalone | jq -e "
            (.[] | select(.id == \"build\") | .permissions) as \$p |
            ([\$p | to_entries[] | select(.value.action == \"shell\" and .value.resource == \"/usr/local/bin/agy -p *\" and .value.effect == \"allow\") | .key] | max) as \$print_idx |
            ([\$p | to_entries[] | select(.value.action == \"shell\" and .value.resource == \"/usr/local/bin/agy models\" and .value.effect == \"allow\") | .key] | max) as \$models_idx |
            ([\$p | to_entries[] | select(.value.action == \"shell\" and .value.resource == \"*--dangerously-skip-permissions*\" and .value.effect == \"deny\") | .key] | max) as \$deny_idx |
            (\$print_idx != null) and (\$models_idx != null) and (\$deny_idx != null) and (\$deny_idx > \$print_idx) and (\$deny_idx > \$models_idx)
        "
    '
    assert_success
}

@test "given copilot OPENCODE_CONFIG_DIR, when rendering starship prompt in a clean directory, then prompt displays copilot indicator without warnings" {
    # shellcheck disable=SC2016
    run bash -c 'cd "$1" && OPENCODE_CONFIG_DIR="$HOME/.config/opencode/profiles/copilot" TERM=xterm-256color starship prompt' _ "$BATS_TEST_TMPDIR"
    assert_success
    assert_output --partial "🤖 copilot"
    refute_output --partial "[WARN]"
}

@test "given OPENCODE_CONFIG_DIR is unset, when rendering starship prompt in a clean directory, then prompt omits opencode profile indicator" {
    # shellcheck disable=SC2016
    run bash -c 'cd "$1" && env -u OPENCODE_CONFIG_DIR TERM=xterm-256color starship prompt' _ "$BATS_TEST_TMPDIR"
    assert_success
    refute_output --partial "🤖"
    refute_output --partial "[WARN]"
}

@test "given deployed bash aliases, when running ocp agy-copilot, then OPENCODE_CONFIG_DIR is exported to agy-copilot" {
    run bash -c 'source "$HOME/.bash_aliases" && ocp agy-copilot && printf "%s" "$OPENCODE_CONFIG_DIR"'
    assert_success
    assert_output "$HOME/.config/opencode/profiles/agy-copilot"
}
