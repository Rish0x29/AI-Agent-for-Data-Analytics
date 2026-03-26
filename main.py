#!/usr/bin/env python3
import argparse
import sys
import display
import agent
from tools import DATASETS


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI Agent for Data Analytics — powered by Claude Opus 4.6"
    )
    parser.add_argument("--query", "-q", help="Run a single query and exit.")
    parser.add_argument("--file", "-f", help="Pre-load a data file as 'default' dataset.")
    parser.add_argument(
        "--no-thinking",
        action="store_true",
        help="Disable extended thinking (faster, lower cost).",
    )
    args = parser.parse_args()

    thinking_enabled = not args.no_thinking
    history: list[dict] = []

    display.print_welcome()

    # Pre-load file if provided
    if args.file:
        initial_query = f"Load the file at '{args.file}' as the 'default' dataset, then describe it."
        display.print_user_message(initial_query)
        history = agent.run(initial_query, history, thinking_enabled=thinking_enabled)

    # Single-shot mode
    if args.query:
        display.print_user_message(args.query)
        agent.run(args.query, history, thinking_enabled=thinking_enabled)
        return

    # Interactive REPL
    display.console.print("\n[dim]Type your question below. Enter [bold]exit[/bold] to quit.[/dim]\n")
    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            display.console.print("\n[dim]Goodbye.[/dim]")
            sys.exit(0)

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "q"):
            display.console.print("[dim]Goodbye.[/dim]")
            break

        if user_input.lower() == "datasets":
            display.print_datasets(DATASETS)
            continue

        display.print_user_message(user_input)
        history = agent.run(user_input, history, thinking_enabled=thinking_enabled)


if __name__ == "__main__":
    main()
