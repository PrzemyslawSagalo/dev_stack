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

@test "given a git repository with secret and template env files, when running git check-ignore, then secrets are ignored and templates stay tracked" {
    local tmp_repo="$BATS_TEST_TMPDIR/repo"
    mkdir -p "$tmp_repo"
    git init "$tmp_repo" >/dev/null 2>&1
    touch "$tmp_repo/.envrc" "$tmp_repo/.envrc.local" "$tmp_repo/.env" "$tmp_repo/.env.local" "$tmp_repo/.env.example" "$tmp_repo/.env.template"

    run git -C "$tmp_repo" check-ignore .envrc .envrc.local .env .env.local

    assert_success
    assert_output --partial ".envrc"
    assert_output --partial ".envrc.local"
    assert_output --partial ".env"
    assert_output --partial ".env.local"

    run git -C "$tmp_repo" check-ignore .env.example .env.template
    assert_failure
}

@test "given the setup.yml playbook, when evaluating .[0].name with yq, then the play name is returned" {
    local repo_root
    repo_root="$(cd "$(dirname "$BATS_TEST_FILENAME")/../../.." && pwd)"

    run yq '.[0].name' "$repo_root/setup.yml"

    assert_success
    assert_output "Setup Development Environment"
}

@test "given an allowed .envrc exporting a variable, when evaluating direnv export bash, then the variable is exported" {
    local test_dir="$BATS_TEST_TMPDIR/direnv"
    mkdir -p "$test_dir"
    echo 'export E2E_TEST_DIRENV_VAR="direnv_e2e_ok"' >"$test_dir/.envrc"

    run bash -c "
        cd '$test_dir'
        direnv allow '$test_dir/.envrc'
        eval \"\$(direnv export bash 2>/dev/null)\"
        [ \"\$E2E_TEST_DIRENV_VAR\" = 'direnv_e2e_ok' ]
    "

    assert_success
}

@test "given a release tarball with matching checksum and an outside directory, when invoking resolve_workspace, then the archive is extracted into a temporary DEST_DIR marked for cleanup" {
    local repo_root
    repo_root="$(cd "$(dirname "$BATS_TEST_FILENAME")/../../.." && pwd)"
    local tmp_release_dir="$BATS_TEST_TMPDIR/release"
    local run_dir="$BATS_TEST_TMPDIR/run"
    mkdir -p "$tmp_release_dir" "$run_dir"

    git -C "$repo_root" archive --format=tar.gz -o "$tmp_release_dir/dev_stack.tar.gz" HEAD
    (cd "$tmp_release_dir" && sha256sum dev_stack.tar.gz >dev_stack.tar.gz.sha256)

    run env TMPDIR="$BATS_TEST_TMPDIR" bash -c "
        cd '$run_dir'
        RELEASE_BASE_URL='file://$tmp_release_dir'
        BOOTSTRAP_SOURCE_ONLY=1 . '$repo_root/bootstrap.sh'
        resolve_workspace
        echo \"DEST_DIR=\$DEST_DIR\"
        echo \"CLEANUP_DEST_DIR=\$CLEANUP_DEST_DIR\"
        [ -f \"\$DEST_DIR/setup.yml\" ]
        [ -d \"\$DEST_DIR/roles/system\" ]
        [ ! -d \"\$DEST_DIR/.git\" ]
        [ \"\$CLEANUP_DEST_DIR\" = \"1\" ]
    "

    assert_success
    assert_output --partial "DEST_DIR=$BATS_TEST_TMPDIR/"
    assert_output --partial "CLEANUP_DEST_DIR=1"
}

@test "given a release tarball with a mismatched checksum, when invoking resolve_workspace, then it fails with a download verification error" {
    local repo_root
    repo_root="$(cd "$(dirname "$BATS_TEST_FILENAME")/../../.." && pwd)"
    local tmp_release_dir="$BATS_TEST_TMPDIR/release"
    local run_dir="$BATS_TEST_TMPDIR/run"
    mkdir -p "$tmp_release_dir" "$run_dir"

    echo "invalid archive payload" >"$tmp_release_dir/dev_stack.tar.gz"
    echo "0000000000000000000000000000000000000000000000000000000000000000  dev_stack.tar.gz" >"$tmp_release_dir/dev_stack.tar.gz.sha256"

    run env TMPDIR="$BATS_TEST_TMPDIR" bash -c "
        cd '$run_dir'
        RELEASE_BASE_URL='file://$tmp_release_dir'
        BOOTSTRAP_SOURCE_ONLY=1 . '$repo_root/bootstrap.sh'
        resolve_workspace
    "

    assert_failure
    assert_output --partial "Failed to download or verify release package"
}

@test "given the dev-stack manual is installed, when running man dev-stack, then the rendered manual is output" {
    run env MANPAGER=cat man dev-stack

    assert_success
    assert_output --partial "dev-stack"
}

@test "given the dev-stack-nvim manual is installed, when running man dev-stack-nvim, then the rendered manual is output" {
    run env MANPAGER=cat man dev-stack-nvim

    assert_success
    assert_output --partial "dev-stack-nvim"
}

@test "given the envrc copier template, when running copier copy with defaults, then .envrc and .env-dev are generated without .copier-answers files" {
    local target_dir="$BATS_TEST_TMPDIR/envrc-project"
    mkdir -p "$target_dir"

    run copier copy --defaults "$HOME/.config/dev_stack/templates/envrc" "$target_dir"
    assert_success

    assert_file_exists "$target_dir/.envrc"
    assert_file_not_empty "$target_dir/.envrc"
    assert_file_exists "$target_dir/.env-dev"
    assert_file_not_empty "$target_dir/.env-dev"
    assert_file_not_exists "$target_dir/.copier-answers.yml"
    assert_file_not_exists "$target_dir/.copier-answers.envrc.yml"

    run find "$target_dir" -maxdepth 1 -name '.copier-answers*'
    assert_success
    assert_output ""

    # shellcheck disable=SC2016
    run grep -Fq 'export CURR_ENV="${CURR_ENV:-dev}"' "$target_dir/.envrc"
    assert_success
    # shellcheck disable=SC2016
    run grep -Fq 'dotenv_if_exists ".env-${CURR_ENV}"' "$target_dir/.envrc"
    assert_success
    run grep -Fq 'layout python3' "$target_dir/.envrc"
    assert_success
    run grep -q '^# Environment variables for dev$' "$target_dir/.env-dev"
    assert_success
    run grep -q '^LOG_LEVEL=INFO$' "$target_dir/.env-dev"
    assert_success
}

@test "given both envrc and dap-python copier templates, when applied to the same directory, then .envrc, .env-dev, and dap_config.lua are generated without .copier-answers files" {
    local target_dir="$BATS_TEST_TMPDIR/combined-project"
    mkdir -p "$target_dir"

    run copier copy --defaults "$HOME/.config/dev_stack/templates/envrc" "$target_dir"
    assert_success

    run copier copy --defaults "$HOME/.config/dev_stack/templates/dap-python" "$target_dir"
    assert_success

    assert_file_exists "$target_dir/.envrc"
    assert_file_exists "$target_dir/.env-dev"
    assert_file_exists "$target_dir/dap_config.lua"
    assert_file_not_empty "$target_dir/dap_config.lua"
    assert_file_not_exists "$target_dir/.copier-answers.yml"
    assert_file_not_exists "$target_dir/.copier-answers.envrc.yml"
    assert_file_not_exists "$target_dir/.copier-answers.dap.yml"

    run find "$target_dir" -maxdepth 1 -name '.copier-answers*'
    assert_success
    assert_output ""

    run grep -q 'Run current file' "$target_dir/dap_config.lua"
    assert_success
}

@test "given an envrc project generated with defaults, when allowing and executing direnv, then direnv activates a python3 virtualenv, exports CURR_ENV, and installs base packages" {
    local target_dir="$BATS_TEST_TMPDIR/envrc-direnv-default"
    mkdir -p "$target_dir"

    run copier copy --defaults "$HOME/.config/dev_stack/templates/envrc" "$target_dir"
    assert_success
    assert_file_exists "$target_dir/.envrc"
    assert_file_exists "$target_dir/.env-dev"

    run direnv allow "$target_dir/.envrc"
    assert_success

    # shellcheck disable=SC2016
    run env -u VIRTUAL_ENV -u CURR_ENV direnv exec "$target_dir" bash -c 'printf "VIRTUAL_ENV=%s\nCURR_ENV=%s\nPOETRY=%s\nPYTEST=%s\nHAS_DEPS=%s\n" "${VIRTUAL_ENV:-}" "${CURR_ENV:-}" "$(command -v poetry || true)" "$(command -v pytest || true)" "$(test -f "${VIRTUAL_ENV}/.dev_stack_deps" && echo yes || echo no)"'
    assert_success
    refute_output --partial "command not found"
    assert_output --partial "VIRTUAL_ENV=$target_dir/.direnv/"
    assert_output --partial "CURR_ENV=dev"
    assert_output --partial "POETRY=$target_dir/.direnv/"
    assert_output --partial "PYTEST=$target_dir/.direnv/"
    assert_line "HAS_DEPS=yes"
    assert_dir_exists "$target_dir/.direnv"
}

@test "given an envrc project generated with install_base_packages=false, when allowing and executing direnv, then direnv activates a python3 virtualenv without installing base packages" {
    local target_dir="$BATS_TEST_TMPDIR/envrc-direnv-no-deps"
    mkdir -p "$target_dir"

    run copier copy --defaults -d install_base_packages=false "$HOME/.config/dev_stack/templates/envrc" "$target_dir"
    assert_success
    assert_file_exists "$target_dir/.envrc"
    assert_file_exists "$target_dir/.env-dev"

    run direnv allow "$target_dir/.envrc"
    assert_success

    # shellcheck disable=SC2016
    run env -u VIRTUAL_ENV -u CURR_ENV direnv exec "$target_dir" bash -c 'printf "VIRTUAL_ENV=%s\nCURR_ENV=%s\nHAS_DEPS=%s\n" "${VIRTUAL_ENV:-}" "${CURR_ENV:-}" "$(test -f "${VIRTUAL_ENV}/.dev_stack_deps" && echo yes || echo no)"'
    assert_success
    refute_output --partial "command not found"
    assert_output --partial "VIRTUAL_ENV=$target_dir/.direnv/"
    assert_output --partial "CURR_ENV=dev"
    assert_line "HAS_DEPS=no"
    assert_dir_exists "$target_dir/.direnv"
}

@test "given an envrc project generated with python_layout=none, when allowing and executing direnv, then direnv exports CURR_ENV without creating .direnv" {
    local target_dir="$BATS_TEST_TMPDIR/envrc-direnv-none"
    mkdir -p "$target_dir"

    run copier copy --defaults -d python_layout=none "$HOME/.config/dev_stack/templates/envrc" "$target_dir"
    assert_success
    assert_file_exists "$target_dir/.envrc"
    assert_file_exists "$target_dir/.env-dev"

    run direnv allow "$target_dir/.envrc"
    assert_success

    # shellcheck disable=SC2016
    run env -u VIRTUAL_ENV -u CURR_ENV direnv exec "$target_dir" bash -c 'printf "VIRTUAL_ENV=%s\nCURR_ENV=%s\n" "${VIRTUAL_ENV:-}" "${CURR_ENV:-}"'
    assert_success
    refute_output --partial "command not found"
    assert_line "VIRTUAL_ENV="
    assert_output --partial "CURR_ENV=dev"
    assert_dir_not_exists "$target_dir/.direnv"
}

@test "given missing global .env, when running dotfiles env tasks, then .env is created with mode 600 and all required variable keys" {
    local repo_root
    repo_root="$(cd "$(dirname "$BATS_TEST_FILENAME")/../../.." && pwd)"
    local tmp_home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$tmp_home"

    run env PATH="$HOME/.local/bin:$PATH" PYTHONUSERBASE="$HOME/.local" HOME="$tmp_home" ansible-playbook -i localhost, -c local "$repo_root/setup.yml" --tags env
    assert_success

    assert_file_exists "$tmp_home/.env"
    assert_file_permission 600 "$tmp_home/.env"

    local var
    for var in GH_TOKEN JIRA_URL JIRA_USERNAME JIRA_API_TOKEN CONFLUENCE_URL CONFLUENCE_USERNAME CONFLUENCE_API_TOKEN NOZBE_API_TOKEN; do
        run grep -Fxq "${var}=" "$tmp_home/.env"
        assert_success
    done
}

@test "given existing global .env with populated and missing keys, when running dotfiles env tasks, then existing values are preserved and only missing keys are appended" {
    local repo_root
    repo_root="$(cd "$(dirname "$BATS_TEST_FILENAME")/../../.." && pwd)"
    local tmp_home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$tmp_home"
    cat <<'EOF' >"$tmp_home/.env"
JIRA_URL=https://keep.example.com
export NOZBE_API_TOKEN="keep-secret"
CUSTOM_VAR=stay
EOF
    chmod 644 "$tmp_home/.env"

    run env PATH="$HOME/.local/bin:$PATH" PYTHONUSERBASE="$HOME/.local" HOME="$tmp_home" ansible-playbook -i localhost, -c local "$repo_root/setup.yml" --tags env
    assert_success

    assert_file_permission 600 "$tmp_home/.env"

    run grep -Fxq "JIRA_URL=https://keep.example.com" "$tmp_home/.env"
    assert_success
    run grep -Fxq 'export NOZBE_API_TOKEN="keep-secret"' "$tmp_home/.env"
    assert_success
    run grep -Fxq "CUSTOM_VAR=stay" "$tmp_home/.env"
    assert_success

    run grep -Ec '^[[:space:]]*(export[[:space:]]+)?JIRA_URL=' "$tmp_home/.env"
    assert_success
    assert_output "1"

    run grep -Ec '^[[:space:]]*(export[[:space:]]+)?NOZBE_API_TOKEN=' "$tmp_home/.env"
    assert_success
    assert_output "1"

    local var
    for var in GH_TOKEN JIRA_USERNAME JIRA_API_TOKEN CONFLUENCE_URL CONFLUENCE_USERNAME CONFLUENCE_API_TOKEN; do
        run grep -Fxq "${var}=" "$tmp_home/.env"
        assert_success
    done
}

@test "given global .env with populated values, when sourcing bash init.sh, then the variables are exported" {
    local tmp_home="$BATS_TEST_TMPDIR/home"
    mkdir -p "$tmp_home"
    cat <<'EOF' >"$tmp_home/.env"
JIRA_URL=https://jira.example.com
NOZBE_API_TOKEN=test_token_123
EOF

    # shellcheck disable=SC2016
    run env -u JIRA_URL -u NOZBE_API_TOKEN HOME="$tmp_home" bash -c 'source "$1" && printf "JIRA_URL=%s\nNOZBE_API_TOKEN=%s\n" "$(printenv JIRA_URL)" "$(printenv NOZBE_API_TOKEN)"' _ "$HOME/.config/bash/init.sh"
    assert_success
    assert_line "JIRA_URL=https://jira.example.com"
    assert_line "NOZBE_API_TOKEN=test_token_123"
}
