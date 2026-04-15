"""CLI entry point for TELL game."""

from __future__ import annotations

import argparse
import curses
import sys
from typing import Optional

from tell.game import Game, GamePhase
from tell.buildings import BuildingType, ERA_NAMES, BUILD_COST
from tell.display import Display


def run_builder(stdscr: curses.window, game: Game) -> None:
    """Run the builder phase with curses interface."""
    display = Display(stdscr)
    display.setup()
    display.cursor_x = game.grid.width // 2
    display.cursor_y = game.grid.height // 2

    event_text = ""

    while game.phase == GamePhase.BUILDER and not game.builder.is_finished:
        display.draw_builder(
            game.grid,
            game.builder.state,
            game.builder.era_name,
            event_text,
        )
        event_text = ""

        key = display.get_input()

        if key == curses.KEY_UP:
            display.move_cursor(0, -1, game.grid.width, game.grid.height)
        elif key == curses.KEY_DOWN:
            display.move_cursor(0, 1, game.grid.width, game.grid.height)
        elif key == curses.KEY_LEFT:
            display.move_cursor(-1, 0, game.grid.width, game.grid.height)
        elif key == curses.KEY_RIGHT:
            display.move_cursor(1, 0, game.grid.width, game.grid.height)
        elif key == ord("b") or key == ord("B"):
            # Build menu — cycle through building types
            building_types = list(BuildingType)
            for bt in building_types:
                cost = BUILD_COST[bt]
                if game.builder.can_build(bt):
                    success = game.builder.place_building(
                        display.cursor_x, display.cursor_y, bt
                    )
                    if success:
                        display.show_message(f"Built {bt.value} at ({display.cursor_x}, {display.cursor_y})")
                        break
            else:
                display.show_message("Cannot build here or cannot afford any building")
        elif key == ord("d") or key == ord("D"):
            success = game.builder.demolish(display.cursor_x, display.cursor_y)
            if success:
                display.show_message("Demolished building")
            else:
                display.show_message("Nothing to demolish")
        elif key == ord("e") or key == ord("E"):
            if game.builder.state.era_index < len(ERA_NAMES) - 1:
                game.builder.advance_era()
                display.show_message(f"Advanced to {game.builder.era_name}")
            else:
                reason = game.builder.collapse()
                display.show_message(f"Civilization collapsed: {reason}")
                game.transition_to_excavator()
                return
        elif key == ord("v") or key == ord("V"):
            summary = game.builder.get_summary()
            msg = " | ".join(f"{k}: {v}" for k, v in summary.items())
            display.show_message(msg)
        elif key == ord("s") or key == ord("S"):
            try:
                game.save("tell_save.json")
                display.show_message("Game saved to tell_save.json")
            except Exception as e:
                display.show_message(f"Save failed: {e}")
        elif key == ord("q") or key == ord("Q"):
            # Quit builder — transition to excavator
            reason = game.builder.collapse()
            display.show_message(f"Civilization collapsed: {reason}")
            game.transition_to_excavator()
            return

        # Process turn
        event = game.builder.process_turn()
        if event is not None:
            event_text = f"EVENT: {event.description}"

    # Auto-transition if builder finished
    if game.phase == GamePhase.BUILDER:
        if not game.builder.state.finished:
            game.builder.collapse()
        game.transition_to_excavator()


def run_excavator(stdscr: curses.window, game: Game) -> None:
    """Run the excavator phase with curses interface."""
    if game.excavator is None:
        return

    display = Display(stdscr)
    display.setup()
    display.cursor_x = game.grid.width // 2
    display.cursor_y = game.grid.height // 2

    profile = None
    last_artifacts = []

    while game.phase == GamePhase.EXCAVATOR and not game.excavator.is_finished:
        display.draw_excavator(
            game.grid,
            game.excavator.state,
            profile=profile,
            artifacts=last_artifacts,
        )
        profile = None
        last_artifacts = []

        key = display.get_input()

        if key == curses.KEY_UP:
            display.move_cursor(0, -1, game.grid.width, game.grid.height)
        elif key == curses.KEY_DOWN:
            display.move_cursor(0, 1, game.grid.width, game.grid.height)
        elif key == curses.KEY_LEFT:
            display.move_cursor(-1, 0, game.grid.width, game.grid.height)
        elif key == curses.KEY_RIGHT:
            display.move_cursor(1, 0, game.grid.width, game.grid.height)
        elif key == ord("x") or key == ord("X"):
            result = game.excavator.dig(display.cursor_x, display.cursor_y)
            if result and result.get("found"):
                msg = f"Dug at ({display.cursor_x}, {display.cursor_y})"
                if "residue" in result:
                    msg += f" — found {result.get('residue_name', 'residue')}"
                if "building" in result:
                    msg += f" — found {result['building_type']}"
                if result.get("disturbed"):
                    msg += " [DISTURBED!]"
                display.show_message(msg)
                last_artifacts = result.get("artifacts", [])
            else:
                display.show_message(result.get("message", "Cannot dig here") if result else "Cannot dig")
        elif key == ord("j") or key == ord("J"):
            text = display.get_text_input("Journal entry: ")
            if text:
                game.excavator.add_journal_entry(
                    display.cursor_x, display.cursor_y, 0, text
                )
                display.show_message("Journal entry added")
        elif key == ord("f") or key == ord("F"):
            interp = display.get_text_input("Feature interpretation: ")
            if interp:
                game.excavator.flag_feature(
                    display.cursor_x, display.cursor_y, 0, interp
                )
                display.show_message(f"Flagged as: {interp}")
        elif key == ord("r") or key == ord("R"):
            artifacts = game.excavator.register.all()
            if artifacts:
                names = [a.name for a in artifacts[:10]]
                display.show_message(f"Artifacts: {', '.join(names)}")
            else:
                display.show_message("No artifacts found yet")
        elif key == ord("v") or key == ord("V"):
            profile = game.excavator.get_profile(display.cursor_x, display.cursor_y)
        elif key == ord("s") or key == ord("S"):
            try:
                game.save("tell_save.json")
                display.show_message("Game saved to tell_save.json")
            except Exception as e:
                display.show_message(f"Save failed: {e}")
        elif key == ord("q") or key == ord("Q"):
            break

        game.excavator.process_turn()

    # Score
    score = game.finish_excavation()
    display.draw_scoring(score)
    display.get_input()


def run_game(stdscr: curses.window, game: Game) -> None:
    """Run the complete game."""
    run_builder(stdscr, game)
    run_excavator(stdscr, game)


def main(argv: Optional[list[str]] = None) -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="tell",
        description="TELL — The Mound: Builder & Excavator. "
                    "Build a civilization, then excavate your own ruins.",
    )
    parser.add_argument(
        "--load", metavar="FILE",
        help="Load a saved game from FILE",
    )
    parser.add_argument(
        "--seed", type=int, default=None,
        help="Random seed for reproducibility",
    )
    parser.add_argument(
        "--journal", action="store_true",
        help="View field journal from last save",
    )

    args = parser.parse_args(argv)

    if args.journal:
        # Show journal from save file
        try:
            from tell.save_load import load_game as lg
            data = lg("tell_save.json")
            journal_data = data.get("journal", {})
            entries = journal_data.get("entries", [])
            if entries:
                print("=== Field Journal ===")
                for e in entries:
                    print(f"  Turn {e['turn']} ({e['x']},{e['y']}): {e['text']}")
            else:
                print("No journal entries found.")
            flags = journal_data.get("flags", [])
            if flags:
                print("\n=== Feature Flags ===")
                for f in flags:
                    print(f"  ({f['x']},{f['y']}) d{f['depth']}: {f['interpretation']}")
        except FileNotFoundError:
            print("No save file found (tell_save.json)")
        except Exception as e:
            print(f"Error loading journal: {e}")
        return

    if args.load:
        try:
            game = Game.load(args.load, seed=args.seed)
        except FileNotFoundError:
            print(f"Save file not found: {args.load}")
            sys.exit(1)
        except Exception as e:
            print(f"Error loading game: {e}")
            sys.exit(1)
    else:
        game = Game(seed=args.seed)

    try:
        curses.wrapper(run_game, game)
    except KeyboardInterrupt:
        print("\nGame interrupted. Your civilization crumbles to dust...")
        sys.exit(0)
