#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
version=4.19.0
runtime="${MERLIN_LEAN_RUNTIME:-${XDG_CACHE_HOME:-$HOME/.cache}/merlin/lean}"
mkdir -p -- "$runtime"
lean="${MERLIN_LEAN_ROOT:-$runtime/lean-$version-linux}"
modules=(Mathlib/Tactic/NormNum.lean Mathlib/Tactic/Ring.lean)
for command in curl tar zstd git unshare prlimit "${MERLIN_LEAN_BWRAP:-/usr/bin/bwrap}"; do
    command -v "$command" >/dev/null || { echo "Missing Lean setup dependency: $command" >&2; exit 1; }
done
if [[ ! -x "$lean/bin/lean" ]]; then
    temporary=$(mktemp -d "$runtime/.lean.XXXXXXXX")
    trap 'rm -rf -- "$temporary"' EXIT
    curl --fail --location --proto '=https' --proto-redir '=https' --retry 1 \
        --connect-timeout 15 --max-time 480 \
        "https://github.com/leanprover/lean4/releases/download/v$version/lean-$version-linux.tar.zst" \
        -o "$temporary/lean.tar.zst"
    tar --zstd -xf "$temporary/lean.tar.zst" -C "$temporary"
    mkdir -p -- "$(dirname -- "$lean")"
    mv -T -- "$temporary/lean-$version-linux" "$lean"
fi
"$lean/bin/lean" --version | grep -Fq "version $version,"
if [[ ${1:-} == --mathlib ]]; then
    export PATH="$lean/bin:$PATH"
    library="$runtime/mathlib-$version"
    if [[ ! -d "$library/.git" ]]; then
        git clone --depth 1 --branch "v$version" https://github.com/leanprover-community/mathlib4.git "$library"
    fi
    (
        cd -- "$library"
        lake exe cache get "${modules[@]}"
    )
    lib="$library/.lake/build/lib/lean"
    for dependency in "$library"/.lake/packages/*/.lake/build/lib/lean; do
        [[ ! -d "$dependency" ]] || lib+=":$dependency"
    done
    export MERLIN_MATHLIB_PATH="$lib"
fi
MERLIN_LEAN_ROOT="$lean" PYTHONPATH="$PWD/portable/merlin_studio" python3 -B - <<'PY'
import os
from lean_check import LeanVerifier
verifier = LeanVerifier()
if os.environ.get("MERLIN_MATHLIB_PATH") and not verifier.mathlib:
    raise SystemExit("Mathlib cache is unavailable inside Lean isolation.")
verification = verifier.claim("(2 + 2 : Int) = 4")
if verification["status"] != "proved":
    raise SystemExit("Lean cannot verify inside the isolated runtime on this host.")
print("Lean is ready. Kernel proof checked: (2 + 2 : Int) = 4.")
PY
printf 'MERLIN_LEAN_ROOT=%s\n' "$lean"
if [[ -n ${MERLIN_MATHLIB_PATH:-} ]]; then
    printf 'MERLIN_MATHLIB_PATH=%s\n' "$MERLIN_MATHLIB_PATH"
fi
