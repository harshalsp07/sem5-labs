#!/usr/bin/env bash
set -euo pipefail

MINICC="./minicc"
TMP_DIR="$(mktemp -d /tmp/minicc_boot_XXXXXX)"
trap 'rm -rf "$TMP_DIR"' EXIT

PASS=0
FAIL=0

check_equiv() {
    local name="$1"
    local src="$2"
    local c_out="$TMP_DIR/${name}.c"
    local bin_out="$TMP_DIR/${name}.out"
    local vm_txt="$TMP_DIR/${name}.vm.txt"
    local gcc_txt="$TMP_DIR/${name}.gcc.txt"

    "$MINICC" --run-only --emit-c "$c_out" "$src" > "$vm_txt"
    gcc -Wall -Wextra -Werror -std=c99 "$c_out" -o "$bin_out"
    "$bin_out" > "$gcc_txt"

    if diff -u "$vm_txt" "$gcc_txt"; then
        echo "[PASS] $name (TAC VM == Native GCC C99)"
        if [[ -s "$vm_txt" ]]; then
            sed 's/^/       out: /' "$vm_txt"
        fi
        PASS=$((PASS + 1))
    else
        echo "[FAIL] $name output mismatch between TAC VM and GCC!"
        FAIL=$((FAIL + 1))
    fi
}

check_reject() {
    local name="$1"
    local src="$2"
    if "$MINICC" --run-only "$src" >/dev/null 2>"$TMP_DIR/${name}.err"; then
        echo "[FAIL] $name unexpectedly succeeded"
        FAIL=$((FAIL + 1))
    else
        echo "[PASS] $name rejected cleanly (exit non-zero)"
        sed 's/^/       diag: /' "$TMP_DIR/${name}.err" | head -n 4
        PASS=$((PASS + 1))
    fi
}

echo "=== MiniC+ Bootstrap Verification Suite ==="

# 1. Backward compatibility with parser/sample*.mc
check_equiv "parser_sample1" "../parser/sample1.mc"
check_equiv "parser_sample2" "../parser/sample2.mc"
check_equiv "parser_sample3" "../parser/sample3.mc"
check_reject "parser_error_sample" "../parser/error_sample.mc"

# 2. Extended MiniC+ language tests (double, print, if/else, while, bool, bootstrap VM)
check_equiv "sample1_base"      "tests/sample1_base.mc"
check_equiv "test_double_math"  "tests/test_double_math.mc"
check_equiv "test_control_flow" "tests/test_control_flow.mc"
check_equiv "test_newton_sqrt"  "tests/test_newton_sqrt.mc"
check_equiv "test_bootstrap_vm" "tests/test_bootstrap_vm.mc"
check_reject "test_errors"      "tests/test_errors.mc"

# 3. Verify 8085 compatibility emitter on pure-int sample1
if "$MINICC" --dump-8085 ../parser/sample1.mc | grep -q "Eligible for direct Intel 8085"; then
    echo "[PASS] 8085_compat_sample1 (emits 2800H+ machine code)"
    PASS=$((PASS + 1))
else
    echo "[FAIL] 8085_compat_sample1 failed"
    FAIL=$((FAIL + 1))
fi

# 4. Verify constant folding reduces TAC instruction count
OPT_OPS=$("$MINICC" tests/test_double_math.mc | awk -F'tac_ops=' '/Summary:/{split($2,a," "); print a[1]}')
NOOPT_OPS=$("$MINICC" --no-opt tests/test_double_math.mc | awk -F'tac_ops=' '/Summary:/{split($2,a," "); print a[1]}')
if [[ "$OPT_OPS" -lt "$NOOPT_OPS" ]]; then
    echo "[PASS] constant_folding (TAC ops reduced: $NOOPT_OPS -> $OPT_OPS)"
    PASS=$((PASS + 1))
else
    echo "[FAIL] constant_folding did not reduce TAC ops ($NOOPT_OPS -> $OPT_OPS)"
    FAIL=$((FAIL + 1))
fi

echo "=== Summary: $PASS passed, $FAIL failed ==="
[[ "$FAIL" -eq 0 ]]
