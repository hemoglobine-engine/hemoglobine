#!/bin/bash
# Invoked by make_editor_app before the signature is applied.
set -euo pipefail
resources=$1
cd "$(dirname "$0")/.."
version=0.0.26
blood=${BLOOD_SDK:-"$HOME/.blood/toolchains/v$version"}
if [[ ! -x "$blood/blood" ]]; then blood=$(dirname "$2"); fi
slang=${SLANG_SDK:-"$HOME/.local/slang"}
if [[ -n ${SLANGC:-} && -z ${SLANG_SDK:-} ]]; then slang=$(dirname "$(dirname "$SLANGC")"); fi
[[ $(BLOOD_TOOLCHAIN=local "$blood/blood" --version) == "blood $version "* ]] || { echo "Set BLOOD_SDK to the extracted Blood $version release." >&2; exit 1; }
"$slang/bin/slangc" -version >/dev/null 2>&1 || { echo 'Set SLANG_SDK to the extracted Slang distribution.' >&2; exit 1; }
stage=$(mktemp -d "${TMPDIR:-/tmp}/hemoglobine-sdk.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
export COPYFILE_DISABLE=1
mkdir "$stage/engine" "$stage/blood" "$stage/slang"
# Copy only workspace files tracked by git. Exclude caches, local projects and builds.
git ls-files -z -- apps assets modules samples shaders templates tools web package.blood package.lock workspace.blood README.md docs ':!tools/picture_review' |
  tar -cf - --null -T - | tar -xf - -C "$stage/engine"
(cd "$blood" && tar -cf - blood std-store share LICENSE THIRD-PARTY-NOTICES.md UNICODE-LICENSE.txt) | tar -xf - -C "$stage/blood"
(cd "$slang" && tar -cf - bin lib share LICENSE LICENSES third-party-notices) | tar -xf - -C "$stage/slang"
tar -czf "$resources/sdk.tar.gz" -C "$stage" engine blood slang
shasum -a 256 "$resources/sdk.tar.gz" | cut -c1-20 > "$resources/sdk.id"
