# Acceptance and diagnosis

Study [01](../reference/notes/01.md) · [03](../reference/notes/03.md) · [06](../reference/notes/06.md) · [08](../reference/notes/08.md) · [10](../reference/notes/10.md) · [12](../reference/notes/12.md) · [18](../reference/notes/18.md) · [20](../reference/notes/20.md) · [21](../reference/notes/21.md)

## CHECK-1 Read the route

Show the untextured view and a thumbnail of the final shot without the HUD. Record the first destination and the next step named by a reviewer.

**Check** Pass when both match the brief in all required cameras. Negative control: hide the distinguishing gap in a duplicate.

**If it fails** Restore the silhouette break or move the overlap. Test again before changing the grade.

## CHECK-2 Separate surface frequency from the screen

Use a known-length edge, the unlit pass and a lateral pan. Inspect a close wall and a distant floor together.

**Check** Pass when density matches your declared asset class, adjacent materials meet cleanly and a repeat does not draw a grid. Negative control: double one panel’s UV repeat.

**If it fails** Check world units, mip choice and texture wrapping in that order. Disable the final filter and repeat.

## CHECK-3 Check exposure and hierarchy

Select per-scene limits from approved captures and record why they exist. Run [measure.py](../tools/README.md#measure-a-capture) with those limits. Inspect the route and any intentional exceptions as a separate human check.

**Check** Pass when selected numerical limits pass and a reviewer can find the cue across the transition. Negative control: test the recorded values of the dark room against the example daylight limits with `measure.py --study 12`.

**If it fails** Diagnose which percentile moved. A lifted P10 alone suggests fill or haze. A shifted full range suggests exposure. Confirm by bypassing one stage at a time.

## CHECK-4 Protect interaction

Capture idle, the most obstructed action, contact and recovery. Include scene motion and the largest UI preset.

**Check** Pass when target, selected state, contact and response can be identified throughout the relevant phase. Negative control: cover the landing with an opaque burst.

**If it fails** Reduce occlusion first. Then separate the feedback in time or position and retest both hands.

## CHECK-5 Review at speed

Replay a fixed route twice on target hardware. Record build, output size, frame budget, median and 95th percentile frame times, worst hitch and its position.

**Check** Pass only against the project’s own frame budget and a clean visual review for shimmer, LOD jumps and edge halos. Negative control: force a hard LOD switch within view.

**If it fails** Separate CPU and GPU timing, isolate the expensive pass, and repeat the route after the change. A still image cannot pass this check.
