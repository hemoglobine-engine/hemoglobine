#!/bin/zsh
# Build the same two files as Make web page in the editor.
set -eu
cd "${0:A:h}/../.."
export PATH="$PATH:$HOME/.blood/bin"
game="$PWD/samples/vespers"
mkdir -p "$game/out"
"${BLOOD:-blood}" build web_export.main -o "$game/out/web_export"
"$game/out/web_export" vespers "$game" "$PWD"
"${BLOOD:-blood}" build web_frame --target wasm32-unknown-unknown --emit cdylib --opt=z -o "$game/out/web_stage/game.wasm"
cp "$game/out/web_stage/game.wasm" "$game/out/web/game.wasm"
chmod 644 "$game/out/web/index.html" "$game/out/web/game.wasm"
wc -c "$game/out/web/"*
node "$game/pack.mjs"
