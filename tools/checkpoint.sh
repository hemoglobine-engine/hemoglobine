#!/usr/bin/env bash
# Plays samples without a window and writes pictures and times: tools/checkpoint.sh NAME [--against COMMIT] [--showcase] [SAMPLE]...
# Only a person starts it. NAME is the folder below out/checkpoints that takes the results, such as 0.
# --against COMMIT plays the samples of that commit too and compares the pictures of both.
# SAMPLE.png is the picture, SAMPLE.txt the times with all workers, and SAMPLE_one_worker.txt those with one worker.
# It ends with a list of what failed. It needs Blood 0.0.22 ($BLOOD, blood on the PATH, or ~/.blood/bin/blood), and uv to compare.
set -uo pipefail
engine=$(cd "$(dirname "$0")/.." && pwd)
export BLOOD=${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}
name=${1:?checkpoint.sh: error: the first word names the checkpoint, such as 0}
shift
against=
showcase=false
samples=()
while [ $# -gt 0 ]; do
	case $1 in
	--showcase) showcase=true ;;
	--against) against=${2:?--against needs a commit}; shift ;;
	-*) echo "checkpoint.sh: error: there is no option $1" >&2; exit 1 ;;
	*) samples+=("$1") ;;
	esac
	shift
done
[ ${#samples[@]} -gt 0 ] || samples=(hello crates forest hills mountains room outpost tactics driving short_story country_roads level_editor widget_gallery starter)
results=$engine/out/checkpoints/$name
failures=()

# What each sample does before its picture. The starter waits for a key at its title.
steps_of() { case $1 in starter) echo "key ENTER; wait 2" ;; *) echo "wait 2" ;; esac; }
entry_of() { case $1 in level_editor) echo level_editor_sample ;; *) echo "$1" ;; esac; }

# A sample that hangs is stopped after two minutes.
play() { perl -e 'alarm shift; exec @ARGV or die' 120 "$@"; }

# play_all SOURCE RESULTS
play_all() {
	local source=$1 to=$2 sample entry folder steps
	local -a options
	mkdir -p "$to"
	for sample in "${samples[@]}"; do
		entry=$(entry_of "$sample")
		folder=$source/samples/$sample
		steps=$(steps_of "$sample")
		options=()
		if "$showcase"; then
			case $sample in
			room) options=(--bounce --reflections) ;;
			forest) options=(--waves --particles --fog --props) ;;
			mountains) options=(--fog --props) ;;
			esac
		fi
		echo "== $sample"
		mkdir -p "$folder/out"
		if ! (cd "$source" && "$BLOOD" build "$entry.main" -o "samples/$sample/out/$entry") >"$to/$sample.log" 2>&1; then failures+=("$to: $sample does not build"); continue; fi
		rm -f "$folder/out/checkpoint.png" "$folder/out/checkpoint_all.txt" "$folder/out/checkpoint_one.txt"
		(cd "$folder" && play "./out/$entry" ${options[@]+"${options[@]}"} --script "$steps; shot checkpoint; profile on; wait 1.2; profile checkpoint_all") >>"$to/$sample.log" 2>&1 || failures+=("$to: $sample ended with an error")
		(cd "$folder" && BLOOD_THREADS=1 play "./out/$entry" ${options[@]+"${options[@]}"} --script "$steps; profile on; wait 1.2; profile checkpoint_one") >>"$to/$sample.log" 2>&1 || failures+=("$to: $sample ended with an error on one worker")
		mv "$folder/out/checkpoint.png" "$to/$sample.png" 2>/dev/null || failures+=("$to: $sample has no picture")
		mv "$folder/out/checkpoint_all.txt" "$to/$sample.txt" 2>/dev/null || failures+=("$to: $sample has no default profile")
		mv "$folder/out/checkpoint_one.txt" "$to/${sample}_one_worker.txt" 2>/dev/null || failures+=("$to: $sample has no single-worker profile")
	done
	if [ "${#failures[@]}" -eq 0 ]; then
		python3 -I "$engine/tools/profile_pairs.py" "$to" "${samples[@]}" > "$to/timings.md" || failures+=("$to: invalid timing report")
	fi
}

if [ -n "$against" ]; then
	commit=$(git -C "$engine" rev-parse --verify "$against^{commit}") || exit 1
	old=$engine/out/checkpoints/sources/$commit
	if [ ! -d "$old" ]; then
		mkdir -p "$old.part" && git -C "$engine" archive "$commit" | tar -x -C "$old.part" && mv "$old.part" "$old" || exit 1
	fi
	play_all "$old" "$results/before"
fi
play_all "$engine" "$results"
if [ -n "$against" ]; then
	"$engine/tools/compare_pictures.py" "$results/before" "$results" | tee "$results/differences.txt" || failures+=("$results: picture comparison failed")
fi
echo
if [ ${#failures[@]} -gt 0 ]; then printf 'FAIL  %s\n' "${failures[@]}" | tee "$results/failures.txt"; exit 1; fi
rm -f "$results/failures.txt"
echo "All ${#samples[@]} samples ended well. The results are in $results"
