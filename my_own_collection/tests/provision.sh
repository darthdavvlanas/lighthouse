#!/usr/bin/env bash
# Run inside a disposable test folder with a local double for yc. No SSH.
set -euo pipefail
cd "$(dirname "$0")/.."
export YC_TEST_DIR
YC_TEST_DIR=$(mktemp -d)
trap 'rm -rf -- "$YC_TEST_DIR"' EXIT
export PATH="$PWD/tests/fixtures:$PATH"
test "$(command -v yc)" = "$PWD/tests/fixtures/yc"
touch "$YC_TEST_DIR/test.pub"
args=(-i localhost, playbooks/provision.yml -e @playbooks/yc.example.yml
      -e "yc_folder_id=testfolder yc_subnet_id=testsubnet yc_ssh_key=$YC_TEST_DIR/test.pub yc_apply=true ansible_python_interpreter=$(command -v python)")
for stage in plan create repeat; do
    flags=()
    if [[ $stage == plan ]]; then flags+=(--check); fi
    echo "Offline yc: $stage"
    ansible-playbook "${args[@]}" "${flags[@]}" | tee "$YC_TEST_DIR/$stage.log"
    case $stage in
        plan) test ! -e "$YC_TEST_DIR/vms.json" ;;
        create) grep -q 'changed=1 ' "$YC_TEST_DIR/create.log" ;;
        repeat) grep -q 'changed=0 ' "$YC_TEST_DIR/repeat.log" ;;
    esac
done
python -c 'import json, sys; assert len(json.load(open(sys.argv[1]))) == 3' "$YC_TEST_DIR/vms.json"
