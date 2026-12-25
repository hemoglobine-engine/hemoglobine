#!/usr/bin/env bash
# Starts a new game from samples/starter: a ball that rolls and jumps, a menu, settings and a save slot.
#   tools/new_game.sh NAME FOLDER [TITLE]
# NAME is the package: small letters, digits and _. FOLDER must not exist yet. TITLE is the name that the player sees.
# The game gets its own Git repository, with this engine at the current commit as a submodule in engine/.
set -euo pipefail
fail() { echo "new_game.sh: error: $1" >&2; exit 1; }
[ $# -eq 2 ] || [ $# -eq 3 ] || fail 'NAME FOLDER [TITLE]'
name=$1 folder=$2 title=${3:-$1}
engine=$(cd "$(dirname "$0")/.." && pwd)
[[ $name =~ ^[a-z][a-z0-9_]*$ ]] || fail "$name is no package name. Use small letters, digits and _"
[[ ! $name =~ ^(std|math|image|hemoglobine)$ ]] || fail "$name is the name of a library. Take another name"
[ ! -e "$engine/$name" ] && [ -z "$(find "$engine/modules" -mindepth 2 -maxdepth 2 -name "$name")" ] || fail "$name is a folder of the engine. Take another name"
[[ $title =~ ^[A-Za-z0-9][A-Za-z0-9\ _-]*$ ]] || fail "use only letters, digits, spaces, - and _ in the title"
[ ! -e "$folder" ] && [ ! -L "$folder" ] || fail "$folder is there already"
url=$(git -C "$engine" remote get-url origin) || fail "the engine has no Git remote with the name origin"

mkdir "$folder"
folder=$(cd "$folder" && pwd)
git -C "$folder" init -q
git clone -q "$engine" "$folder/engine"
git -C "$folder/engine" remote set-url origin "$url"
git -C "$folder" submodule --quiet add "$url" engine
mkdir "$folder/assets"
cp -RL "$engine/samples/hello/assets/fonts" "$folder/assets/fonts"
cp "$engine/package.lock" "$folder/package.lock"
for source in "$engine"/samples/starter/*.blood; do
	file=$(basename "$source")
	[ "$file" != package.blood ] || continue
	sed -e "s/^namespace starter\$/namespace $name/" -e "s/\"Starter\"/\"$title\"/" -e 's#"../../shaders"#"engine/shaders"#' -e 's#"../hello/assets/#"assets/#' "$source" > "$folder/$file"
done
sed -e "s/\"starter\"/\"$name\"/" -e "s/\"starter\.main\"/\"$name.main\"/" -e 's#"../.."#"engine"#' "$engine/samples/starter/package.blood" > "$folder/package.blood"
cat > "$folder/workspace.blood" <<END
Workspace { members: [".", "engine"], toolchain: "0.0.22" }
END
cat > "$folder/.gitignore" <<END
/out/
.blood/
.DS_Store
END
cat > "$folder/run.sh" <<END
#!/usr/bin/env bash
# Builds the game and starts it. It needs Blood 0.0.22 (\$BLOOD, or blood on the PATH).
set -euo pipefail
cd "\$(dirname "\$0")"
mkdir -p out
"\${BLOOD:-blood}" build $name.main -o out/$name
exec ./out/$name "\$@"
END
cat > "$folder/app.sh" <<END
#!/usr/bin/env bash
# Builds "out/$title.app", to open with a double click. It needs Blood 0.0.22 (\$BLOOD, or blood on the PATH).
set -euo pipefail
cd "\$(dirname "\$0")"
mkdir -p out
"\${BLOOD:-blood}" build $name.main -o out/$name
rm -rf "out/$title.app"
engine/tools/app.sh --app "out/$title.app" --program out/$name --id "local.${name//_/-}" assets engine/shaders
END
chmod +x "$folder/run.sh" "$folder/app.sh"
git -C "$folder" add -A
echo "$folder is ready. Start the game with $folder/run.sh"
