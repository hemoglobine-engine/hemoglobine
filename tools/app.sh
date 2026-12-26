#!/usr/bin/env bash
# Makes a macOS app from a built program and its files.
#   tools/app.sh --app "out/My Game.app" --program out/my_game --id local.my_game [--icon PICTURE.png] [--version 0.1] [--category CATEGORY] FILE ...
# Start it in the folder of the game. Each FILE is a file or a folder with a path inside that folder. The app holds it under the same
# path, and application.App reads it there. If a FILE holds a Slang shader, the program compiles the shaders into the app, so another Mac needs no slangc.
# CATEGORY is a type of Apple, for example public.app-category.puzzle-games.
# The script does not overwrite an app. Remove the old one first.
set -euo pipefail
fail() { echo "app.sh: error: $1" >&2; exit 1; }
app='' program='' id='' icon='' version=0.1 category=public.app-category.games
files=()
while [ $# -gt 0 ]; do
	case $1 in
		--app|--program|--id|--icon|--version|--category)
			[ $# -ge 2 ] || fail "$1 needs a value"
			case $1 in
				--app) app=$2 ;;
				--program) program=$2 ;;
				--id) id=$2 ;;
				--icon) icon=$2 ;;
				--version) version=$2 ;;
				--category) category=$2 ;;
			esac
			shift 2 ;;
		--*) fail "unknown option $1" ;;
		*) files+=("$1"); shift ;;
	esac
done
[ -n "$app" ] && [ -n "$program" ] && [ -n "$id" ] && [ ${#files[@]} -gt 0 ] || fail 'give --app, --program, --id and at least one FILE'
[[ $app == *.app ]] || fail "$app does not end with .app"
[ ! -e "$app" ] || fail "$app is there already. Remove it first"
[ -f "$program" ] || fail "there is no program $program"
[ -z "$icon" ] || [ -f "$icon" ] || fail "there is no picture $icon"
for file in "${files[@]}"; do
	[[ $file != /* && /$file/ != */../* ]] || fail "$file is not a path inside this folder"
	[ -e "$file" ] || fail "there is no $file"
done

resources=$app/Contents/Resources
plist=$app/Contents/Info.plist
mkdir -p "$app/Contents/MacOS" "$resources"
cp "$program" "$app/Contents/MacOS/"
for file in "${files[@]}"; do
	mkdir -p "$resources/$(dirname "$file")"
	cp -RL "$file" "$resources/$(dirname "$file")/"
done
if [ -f rules.json ]; then cp rules.json "$resources/rules.json"; fi
if [ -f terrain.json ]; then
    cp terrain.json "$resources/terrain.json"
    mkdir -p "$resources/assets/terrain"
    cp -n "$(dirname "$0")"/../assets/terrain/* "$resources/assets/terrain/"
fi
plutil -create xml1 "$plist"
set_key() { plutil -insert "$1" "-$2" "$3" "$plist"; }
set_key CFBundleName string "$(basename "$app" .app)"
set_key CFBundleIdentifier string "$id"
set_key CFBundleExecutable string "$(basename "$program")"
set_key CFBundlePackageType string APPL
set_key CFBundleShortVersionString string "$version"
set_key LSMinimumSystemVersion string 14.0
set_key LSApplicationCategoryType string "$category"
set_key NSHighResolutionCapable bool YES
if [ -n "$icon" ]; then
	iconset=${app%.app}.iconset
	mkdir -p "$iconset"
	for size in 16 32 128 256 512; do
		sips -z $size $size "$icon" --out "$iconset/icon_${size}x$size.png" >/dev/null
		sips -z $((size * 2)) $((size * 2)) "$icon" --out "$iconset/icon_${size}x$size@2x.png" >/dev/null
	done
	iconutil -c icns "$iconset" -o "$resources/icon.icns"
	set_key CFBundleIconFile string icon
fi
if [ -n "$(find "$resources" -name '*.slang' -print -quit)" ]; then
	# Only the program knows the whole source of its shaders. With this word it starts no game: it compiles them into its own app and ends.
	"$app/Contents/MacOS/$(basename "$program")" --pack-shaders || { rm -r "$app"; fail 'the program could not put its compiled shaders into the app'; }
	# An older program does not know the word, runs as a game and can end with 0 too. One that knows it always makes this folder.
	[ -d "$resources/compiled_shaders" ] || { rm -r "$app"; fail 'the program does not know --pack-shaders. Build it again, and let it call application.App.new'; }
fi
codesign --force --sign - "$app"
du -sh "$app"
