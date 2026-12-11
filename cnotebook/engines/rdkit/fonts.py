"""Paths to the bundled Liberation Sans font (SIL OFL 1.1, licence in cnotebook/fonts)."""

from pathlib import Path

_FONT_DIR = Path(__file__).resolve().parents[2] / "fonts"


def font_path(bold: bool = False) -> str:
    """Absolute path of the bundled Liberation Sans TrueType file.

    Liberation Sans has Arial's metrics, so RDKit text takes the space OpenEye's Arial takes.
    """
    return str(_FONT_DIR / ("LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"))
