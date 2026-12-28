# Interface and type

Study [06](../reference/notes/06.md) · [20](../reference/notes/20.md) · [21](../reference/notes/21.md)

## UI-1 Use screen edges deliberately

Keep persistent status near an edge and leave the sightline quiet. Group related meters by baseline and distinguish them by icon or end shape. Keep transient information away from the next landing.

**Check** Use the widest possible status values and a near-empty state. Test the smallest viewport with UI scaling raised.

**If it fails** If two meters run together, separate their tracks or alter their caps. If a label clips, allow the group to reflow.

## UI-2 Choose a reading order

In study 20 a broad list leads to equipment and then to numbers. Decide whether the user is browsing, comparing or equipping. Align numeric values on the right and give the focused row a marker as well as a fill.

**Check** Move focus using only directional input. At every step, name the selected item, its effect and the control that closes the view.

**If it fails** If the eye lands on the border, remove texture under the text. Give long labels a second line or an expandable detail region.

## UI-3 Budget contrast against the live background

Measure after compositing. For a proposed small-text floor of 4.5 to 1, compare the solid text interior with the brightest likely backing for light text. Convert sRGB channels to linear light first. [contrast.py](../tools/contrast.py) does the calculation. The floor of 4.5 is that of [WCAG 2.2, criterion 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) for normal text. Your project may choose a higher one.

**Check** Test text over fire, open sky and moving water. Confirm readability at the smallest intended size. A colour pair alone cannot approve a typeface.

**If it fails** Add a steadier backing before making the font heavier. If the backing covers a face, change anchoring and page the text.

## UI-4 Keep the speaker in frame

Anchor the dialogue region below the speaker’s important features. Let eye direction and local light hold attention. Plan for translation, long names and a visible continuation cue.

**Check** Test twice the normal line length with the tallest portrait or helmet. Check a light and a dark background.

**If it fails** Reserve height for the name and prompt. Break at a sentence boundary before reducing text size.
