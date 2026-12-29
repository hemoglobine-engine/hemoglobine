"""The conversion options shared by editor imports and tools/models.sh."""
import json
import math
from pathlib import Path


def read_import(model):
    path = Path(model).with_suffix(".import.json")
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} needs a JSON object")
    return data


def options(data):
    # Identity transform, glTF's Y up, models.sh's uncapped textures and
    # levels.py's normal distance-based level selection are the old defaults.
    scale = data.get("scale", 1)
    axis = data.get("up_axis", "Y")
    pixels = data.get("max_texture_size", 0)
    detail = data.get("detail", "auto")
    if type(scale) not in (int, float) or not math.isfinite(scale) or scale <= 0:
        raise ValueError("Scale must be a finite positive number")
    if axis not in ("Y", "Z"):
        raise ValueError("Choose Y or Z as the up axis")
    if type(pixels) is not int or pixels < 0:
        raise ValueError("Use a whole number of pixels, or 0 for original size")
    if detail not in ("auto", "full"):
        raise ValueError("Choose auto or full detail")
    return dict(scale=float(scale), up_axis=axis, max_texture_size=pixels, detail=detail)
