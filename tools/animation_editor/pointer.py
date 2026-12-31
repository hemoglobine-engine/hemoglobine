"""Rows that need a hand on a mouse or an eye on a picture. The driver says what to do and never that they pass."""
MOUSE = {
    "A10": "Click a dot, drag an arrow, a plane and a ring, press X, Y and Z, type a number, press Escape in a drag. Compare the source with `animation_move` and `animation_turn` of the same amount. Escape gives back the bytes from before the drag.",
    "R3": "Level stage of a sample: move, turn and size an object with the handles and with typed numbers. Compare the level file and the picture with the same steps in the editor of 80438a32.",
    "M4": "The same move and the same turn once with the mouse and once with the action. Compare the bytes of both sources.",
}
PICTURE = {
    "A9": "Crops of the stage: idle, hover, selected, drag on one axis, at a limit, blocked by a contact. Selected is amber, the hovered grip is white, only the active axis shows with its number, the allowed arc is drawn, a block is red with both shapes named.",
    "C11": "Front and side of John with the shape overlay. The shapes come from the drawn body, and no outline lies inside of it.",
    "R1": "`--baseline FOLDER` with the new editor, then `--compare OLD FOLDER`: every page is identical outside of the Animation tab.",
    "R2": "The same for the Animation tab with hidden handles: identical outside of the rectangle of the new buttons.",
    "R4": "`git diff --stat START -- modules/rendering shaders` is empty, and the pictures of the body with hidden handles are identical.",
    "L2": "No editor: `samples/studio/run.sh rig` prints the sheet, and its owner compares it with the skeleton file.",
}
