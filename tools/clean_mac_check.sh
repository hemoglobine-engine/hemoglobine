#!/bin/bash
# Checks packaged Hemoglobine games on a Mac without developer tools: bash clean_mac_check.sh
# Put this script, the .zip archives, their .args files and SHA256SUMS into one folder on that Mac. Start the script there in Terminal.
# The script uses only programs that macOS installs. It writes results.txt and the folder evidence beside itself.
# Do not start git, xcrun, otool, lipo, clang or make on that Mac: macOS then offers to install the developer tools.
set -u
cd "$(dirname "$0")" || exit 1
here=$(pwd -P)
if [ -e "$here/apps" ] || [ -e "$here/evidence" ] || [ -e "$here/results.txt" ]; then
	echo "Remove apps, evidence and results.txt in $here first. They are left from an earlier check."
	exit 1
fi
results=$here/results.txt
evidence=$here/evidence
mkdir "$here/apps" "$evidence"
: > "$results"
failed=0
say() { echo "$1" | tee -a "$results"; }
gate() {
	if [ "$2" = yes ]; then
		say "PASS $1: $3"
	else
		say "FAIL $1: $3"
		failed=1
	fi
}
version_at_least() {
	local IFS=.
	local have=($1) need=($2) i h n
	for i in 0 1 2; do
		h=${have[$i]:-0}
		n=${need[$i]:-0}
		if [ "$h" -gt "$n" ]; then return 0; fi
		if [ "$h" -lt "$n" ]; then return 1; fi
	done
	return 0
}
digest_of() { (cd "$1" && find . -type f -print0 | sort -z | xargs -0 shasum -a 256 | shasum -a 256 | cut -d ' ' -f 1); }

system=$(sw_vers -productVersion)
say "NOTE macOS $system, build $(sw_vers -buildVersion), $(uname -m)"
if [ "$(uname -m)" = arm64 ]; then gate machine yes "Apple silicon"; else gate machine no "$(uname -m) is not arm64"; fi
clean=yes
dirty() {
	say "NOTE not clean: $1"
	clean=no
}
if xcode-select -p >/dev/null 2>&1; then dirty "developer directory $(xcode-select -p 2>/dev/null)"; fi
for path in /Library/Developer/CommandLineTools /opt/homebrew/bin /usr/local/Cellar "$HOME/.blood" "$HOME/.local/slang" "$HOME/Library/Caches/hemoglobine"; do
	if [ -e "$path" ]; then dirty "$path exists"; fi
done
for path in /Applications/Xcode*.app; do
	if [ -e "$path" ]; then dirty "$path exists"; fi
done
for tool in slangc blood spirv-val; do
	if command -v "$tool" >/dev/null 2>&1; then dirty "$tool is on PATH"; fi
done
gate clean "$clean" "developer tools, compilers and engine caches"

if [ -f "$here/SHA256SUMS" ] && shasum -a 256 -c SHA256SUMS >"$evidence/digests.txt" 2>&1; then
	gate digests yes "every archive matches SHA256SUMS"
else
	gate digests no "see evidence/digests.txt"
fi

count=0
for zip in "$here"/*.zip; do
	[ -e "$zip" ] || continue
	count=$((count + 1))
	name=$(basename "$zip" .zip)
	mkdir "$here/apps/$name"
	ditto -x -k "$zip" "$here/apps/$name"
	app=$(find "$here/apps/$name" -maxdepth 1 -name '*.app' -print | head -n 1)
	if [ -z "$app" ]; then
		gate "$name extract" no "the archive holds no .app"
		continue
	fi
	gate "$name extract" yes "$(basename "$app")"
	if codesign --verify --deep --strict "$app" >"$evidence/$name.codesign.txt" 2>&1; then
		gate "$name signature" yes "codesign --verify --deep --strict"
	else
		gate "$name signature" no "see evidence/$name.codesign.txt"
	fi
	codesign -dv "$app" >>"$evidence/$name.codesign.txt" 2>&1
	xattr -l "$app" >"$evidence/$name.xattr.txt" 2>&1
	if xattr -p com.apple.quarantine "$app" >/dev/null 2>&1; then
		say "NOTE $name carries com.apple.quarantine"
	else
		say "NOTE $name carries no com.apple.quarantine"
	fi
	minimum=$(plutil -extract LSMinimumSystemVersion raw "$app/Contents/Info.plist" 2>/dev/null)
	if [ -n "$minimum" ] && version_at_least "$system" "$minimum"; then
		gate "$name system" yes "needs macOS $minimum, has $system"
	else
		gate "$name system" no "needs macOS ${minimum:-unknown}, has $system"
	fi
	identifier=$(plutil -extract CFBundleIdentifier raw "$app/Contents/Info.plist" 2>/dev/null)
	executable=$(plutil -extract CFBundleExecutable raw "$app/Contents/Info.plist" 2>/dev/null)
	arguments=
	if [ -f "$here/$name.args" ]; then arguments=$(head -n 1 "$here/$name.args"); fi
	before=$(digest_of "$app")
	for round in 1 2 3; do
		if [ "$round" = 3 ] && [ -z "$arguments" ]; then continue; fi
		answer=r
		while [ "$answer" = r ]; do
			touch "$evidence/$name.marker$round"
			echo
			echo "Launch $round of $name starts now. Look at the game. Then quit the game with Command-Q."
			if [ "$round" = 3 ]; then
				# The words of one .args line become separate arguments.
				# shellcheck disable=SC2086
				open -W -n "$app" --args $arguments
			else
				open -W -n "$app"
			fi
			echo "If macOS refused to open $name: open System Settings, Privacy & Security, choose Open Anyway, then answer r."
			answer=
			while [ "$answer" != y ] && [ "$answer" != n ] && [ "$answer" != r ]; do
				printf 'Did %s show its scene in a window and quit on Command-Q? y = yes, n = no, r = retry after Open Anyway: ' "$name"
				read -r answer
			done
			if [ "$answer" = r ]; then say "NOTE $name launch $round needed Open Anyway"; fi
		done
		if [ "$answer" = y ]; then
			gate "$name launch $round" yes "the user saw the scene"
		else
			gate "$name launch $round" no "the user did not see the scene"
		fi
		crashes=$(find "$HOME/Library/Logs/DiagnosticReports" -name "${executable:-unknown}*.ips" -newer "$evidence/$name.marker$round" 2>/dev/null | wc -l | tr -d ' ')
		if [ "$crashes" = 0 ]; then
			gate "$name crash reports $round" yes "none"
		else
			gate "$name crash reports $round" no "$crashes new files in ~/Library/Logs/DiagnosticReports"
		fi
		find "$HOME/Library/Application Support" -type f -newer "$evidence/$name.marker$round" >"$evidence/$name.files$round.txt" 2>/dev/null
		say "NOTE $name launch $round wrote $(wc -l <"$evidence/$name.files$round.txt" | tr -d ' ') files below ~/Library/Application Support"
	done
	if [ "$(digest_of "$app")" = "$before" ]; then
		gate "$name unchanged" yes "no file inside the app changed"
	else
		gate "$name unchanged" no "a file inside the app changed"
	fi
	if codesign --verify --deep --strict "$app" >>"$evidence/$name.codesign.txt" 2>&1; then
		gate "$name signature after launches" yes "codesign --verify --deep --strict"
	else
		gate "$name signature after launches" no "see evidence/$name.codesign.txt"
	fi
	if [ -n "$identifier" ] && [ -d "$(getconf DARWIN_USER_CACHE_DIR)$identifier" ]; then
		say "NOTE $name has a system graphics cache for $identifier"
	else
		say "NOTE $name has no system graphics cache for ${identifier:-unknown}"
	fi
done
if [ "$count" = 0 ]; then gate archives no "no .zip beside the script"; fi
if [ "$failed" = 0 ]; then say "RESULT PASS"; else say "RESULT FAIL"; fi
exit "$failed"
