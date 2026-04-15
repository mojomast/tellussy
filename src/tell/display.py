"""curses-based display for TELL game.

Renders the grid, status panels, and handles user input.
"""

from __future__ import annotations

import curses
import textwrap
from typing import Optional

from tell.buildings import BuildingType, BUILDING_SYMBOLS, ERA_NAMES, BUILD_COST
from tell.grid import Grid
from tell.builder import Builder, BuilderState
from tell.excavator import Excavator, ExcavatorState
from tell.journal import FieldJournal
from tell.artifacts import ArtifactRegister


# Color pair constants
COLOR_DEFAULT = 0
COLOR_HIGHLIGHT = 1
COLOR_BUILDING = 2
COLOR_RESIDUE = 3
COLOR_EMPTY = 4
COLOR_CURSOR = 5
COLOR_STATUS = 6
COLOR_EVENT = 7
COLOR_ARTIFACT = 8


def init_colors() -> None:
    """Initialize curses color pairs."""
    if not curses.has_colors():
        return
    curses.init_pair(COLOR_HIGHLIGHT, curses.COLOR_WHITE, curses.COLOR_BLUE)
    curses.init_pair(COLOR_BUILDING, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(COLOR_RESIDUE, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    curses.init_pair(COLOR_EMPTY, curses.COLOR_DIM if hasattr(curses, 'COLOR_DIM') else curses.COLOR_WHITE, curses.COLOR_BLACK)
    curses.init_pair(COLOR_CURSOR, curses.COLOR_BLACK, curses.COLOR_WHITE)
    curses.init_pair(COLOR_STATUS, curses.COLOR_CYAN, curses.COLOR_BLACK)
    curses.init_pair(COLOR_EVENT, curses.COLOR_RED, curses.COLOR_BLACK)
    curses.init_pair(COLOR_ARTIFACT, curses.COLOR_MAGENTA, curses.COLOR_BLACK)


def _char_with_attr(char: str, layer_index: int, is_cursor: bool) -> tuple[str, int]:
    """Determine character and attribute for a grid cell."""
    if is_cursor:
        return char, curses.color_pair(COLOR_CURSOR) | curses.A_BOLD

    if char == ".":
        return char, curses.color_pair(COLOR_EMPTY)
    elif char == "?":
        return char, curses.color_pair(COLOR_DEFAULT) | curses.A_DIM
    elif char in BUILDING_SYMBOLS.values():
        return char, curses.color_pair(COLOR_BUILDING) | curses.A_BOLD
    elif char in ("*", "%", "+", "~", "o", "#", "=", "$"):
        return char, curses.color_pair(COLOR_RESIDUE)
    else:
        return char, curses.color_pair(COLOR_DEFAULT)


class Display:
    """Handles all curses rendering and input for TELL."""

    def __init__(self, stdscr: curses.window) -> None:
        self.stdscr = stdscr
        self.cursor_x = 0
        self.cursor_y = 0
        self.message = ""
        self.message_timer = 0

    def setup(self) -> None:
        """Initialize display settings."""
        curses.curs_set(0)  # Hide cursor
        self.stdscr.clear()
        self.stdscr.refresh()
        init_colors()

    def show_message(self, text: str, duration: int = 3) -> None:
        """Show a temporary message."""
        self.message = text
        self.message_timer = duration

    def draw_builder(
        self,
        grid: Grid,
        state: BuilderState,
        era_name: str,
        event_text: str = "",
    ) -> None:
        """Draw the builder phase screen."""
        self.stdscr.clear()
        max_y, max_x = self.stdscr.getmaxyx()

        # Title
        title = f"TELL — Builder Phase — {era_name} (Era {state.era_index + 1})"
        try:
            self.stdscr.addstr(0, 0, title[:max_x], curses.color_pair(COLOR_STATUS) | curses.A_BOLD)
        except curses.error:
            pass

        # Grid
        grid_offset_y = 2
        grid_offset_x = 1
        view = grid.builder_view(state.era_index)

        for y, row in enumerate(view):
            if grid_offset_y + y >= max_y - 6:
                break
            for x, char in enumerate(row):
                if grid_offset_x + x >= max_x - 25:
                    break
                is_cursor = (x == self.cursor_x and y == self.cursor_y)
                ch, attr = _char_with_attr(char, 0, is_cursor)
                try:
                    self.stdscr.addch(grid_offset_y + y, grid_offset_x + x, ord(ch), attr)
                except curses.error:
                    pass

        # Status panel (right side)
        panel_x = min(max_x - 24, grid.width + 3)
        status_lines = [
            f"Turn: {state.turn}/{state.max_turns}",
            f"Population: {state.population}",
            f"Food: {state.food}",
            f"Materials: {state.materials}",
            f"Wealth: {state.wealth}",
            f"Morale: {state.morale}",
            f"Culture: {state.culture.value}",
            f"Built: {state.buildings_placed}",
            "",
            "Controls:",
            "Arrows: Move",
            "B: Build",
            "D: Demolish",
            "E: Advance Era",
            "V: View Summary",
            "S: Save",
            "Q: Quit",
        ]
        for i, line in enumerate(status_lines):
            if grid_offset_y + i >= max_y:
                break
            try:
                self.stdscr.addstr(grid_offset_y + i, panel_x, line[:max_x - panel_x], curses.color_pair(COLOR_STATUS))
            except curses.error:
                pass

        # Event message
        if event_text:
            try:
                wrapped = textwrap.wrap(event_text, width=max_x - 2)
                for i, line in enumerate(wrapped[:2]):
                    self.stdscr.addstr(max_y - 4 + i, 1, line, curses.color_pair(COLOR_EVENT))
            except curses.error:
                pass

        # Message bar
        if self.message_timer > 0:
            try:
                self.stdscr.addstr(max_y - 1, 0, self.message[:max_x], curses.color_pair(COLOR_HIGHLIGHT))
            except curses.error:
                pass
            self.message_timer -= 1

        self.stdscr.refresh()

    def draw_excavator(
        self,
        grid: Grid,
        state: ExcavatorState,
        profile: list[dict] | None = None,
        artifacts: list[str] | None = None,
    ) -> None:
        """Draw the excavator phase screen."""
        self.stdscr.clear()
        max_y, max_x = self.stdscr.getmaxyx()

        # Title
        title = f"TELL — Excavation Phase — Turn {state.turn}"
        try:
            self.stdscr.addstr(0, 0, title[:max_x], curses.color_pair(COLOR_STATUS) | curses.A_BOLD)
        except curses.error:
            pass

        # Grid — show excavated view
        grid_offset_y = 2
        grid_offset_x = 1

        for y in range(grid.height):
            if grid_offset_y + y >= max_y - 8:
                break
            for x in range(grid.width):
                if grid_offset_x + x >= max_x - 25:
                    break
                cell = grid.get_cell(x, y)
                is_cursor = (x == self.cursor_x and y == self.cursor_y)

                # Show the topmost excavated layer, or topsoil
                char = "."
                for layer in reversed(cell.layers):
                    if layer.excavated:
                        char = layer.display_char
                        break

                ch, attr = _char_with_attr(char, 0, is_cursor)
                try:
                    self.stdscr.addch(grid_offset_y + y, grid_offset_x + x, ord(ch), attr)
                except curses.error:
                    pass

        # Status panel
        panel_x = min(max_x - 24, grid.width + 3)
        status_lines = [
            f"Budget: {state.field_season_budget}",
            f"Digs: {state.digs_performed}",
            f"Disturbed: {state.total_disturbances}",
            "",
            "Controls:",
            "Arrows: Move",
            "X: Dig",
            "J: Journal Entry",
            "F: Flag Feature",
            "R: Artifact Register",
            "V: Vertical Profile",
            "S: Save",
            "Q: Finish & Score",
        ]
        for i, line in enumerate(status_lines):
            if grid_offset_y + i >= max_y:
                break
            try:
                self.stdscr.addstr(grid_offset_y + i, panel_x, line[:max_x - panel_x], curses.color_pair(COLOR_STATUS))
            except curses.error:
                pass

        # Profile or artifacts at bottom
        info_y = max_y - 7
        if profile:
            try:
                self.stdscr.addstr(info_y, 0, "=== Vertical Profile ===", curses.color_pair(COLOR_STATUS))
                for i, entry in enumerate(profile[:5]):
                    text = f"  Depth {entry.get('depth', '?')}: {entry}"
                    self.stdscr.addstr(info_y + 1 + i, 0, text[:max_x])
            except curses.error:
                pass

        if artifacts:
            try:
                art_y = info_y + 6 if profile else info_y
                self.stdscr.addstr(art_y, 0, f"Artifacts: {', '.join(artifacts[:5])}", curses.color_pair(COLOR_ARTIFACT))
            except curses.error:
                pass

        # Message bar
        if self.message_timer > 0:
            try:
                self.stdscr.addstr(max_y - 1, 0, self.message[:max_x], curses.color_pair(COLOR_HIGHLIGHT))
            except curses.error:
                pass
            self.message_timer -= 1

        self.stdscr.refresh()

    def draw_scoring(self, score_breakdown) -> None:
        """Draw the final scoring screen."""
        self.stdscr.clear()
        max_y, max_x = self.stdscr.getmaxyx()

        lines = [
            "╔═══════════════════════════════════════╗",
            "║     EXCAVATION REPORT — FINAL SCORE   ║",
            "╠═══════════════════════════════════════╣",
            f"║  Chronological Accuracy:  {score_breakdown.chronological_accuracy:3d}/30      ║",
            f"║  Feature Identification:  {score_breakdown.feature_identification:3d}/30      ║",
            f"║  Narrative Quality:       {score_breakdown.narrative_quality:3d}/20      ║",
            f"║  Excavation Care:         {score_breakdown.excavation_care:3d}/20      ║",
            "╠═══════════════════════════════════════╣",
            f"║  TOTAL:                  {score_breakdown.total:3d}/100     ║",
            "╚═══════════════════════════════════════╝",
            "",
            "Press any key to exit.",
        ]

        start_y = max(0, (max_y - len(lines)) // 2)
        for i, line in enumerate(lines):
            if start_y + i >= max_y:
                break
            try:
                self.stdscr.addstr(start_y + i, max(0, (max_x - len(line)) // 2), line[:max_x],
                                   curses.color_pair(COLOR_STATUS) | curses.A_BOLD)
            except curses.error:
                pass

        self.stdscr.refresh()

    def get_input(self) -> int:
        """Get a single keypress."""
        return self.stdscr.getch()

    def move_cursor(self, dx: int, dy: int, grid_width: int, grid_height: int) -> None:
        """Move cursor with bounds checking."""
        self.cursor_x = max(0, min(grid_width - 1, self.cursor_x + dx))
        self.cursor_y = max(0, min(grid_height - 1, self.cursor_y + dy))

    def get_text_input(self, prompt: str) -> str:
        """Get text input from user using a simple prompt."""
        max_y, max_x = self.stdscr.getmaxyx()
        try:
            self.stdscr.addstr(max_y - 2, 0, prompt[:max_x], curses.color_pair(COLOR_HIGHLIGHT))
            self.stdscr.refresh()
            curses.echo()
            input_str = self.stdscr.getstr(max_y - 2, len(prompt), 60).decode("utf-8", errors="replace")
            curses.noecho()
            return input_str.strip()
        except curses.error:
            curses.noecho()
            return ""
