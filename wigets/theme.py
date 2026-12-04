"""Colour themes for the widgets.

Module: theme.py
Description: Dark / light palettes shared by every widget.
Usage: from wigets.theme import get_theme
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    """One colour palette."""

    name: str
    bg: str
    bg_alt: str
    fg: str
    fg_dim: str
    accent: str
    border: str
    danger: str


DARK = Theme(
    name="dark",
    bg="#1e1e2e",
    bg_alt="#2a2a3d",
    fg="#e6e6f0",
    fg_dim="#9a9ab0",
    accent="#7c8cff",
    border="#3a3a52",
    danger="#ff7b7b",
)

LIGHT = Theme(
    name="light",
    bg="#f5f5fa",
    bg_alt="#e8e8f2",
    fg="#1e1e2e",
    fg_dim="#5a5a72",
    accent="#4a5cff",
    border="#c8c8dc",
    danger="#d64545",
)


def get_theme(name: str) -> Theme:
    """Return the palette for ``name`` (unknown names fall back to dark)."""
    return LIGHT if name == "light" else DARK
