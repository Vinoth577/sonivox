"""Run a small parser demonstration."""

import argparse

from sonivox.config import load_config
from sonivox.parser import CommandParser


def main() -> None:
    argument_parser = argparse.ArgumentParser(description="Sonivox offline voice command core")
    argument_parser.add_argument("--config", help="Path to config.json")
    args = argument_parser.parse_args()
    config = load_config(args.config)
    parser = CommandParser()
    print(f"Loaded config: {config.config_path}")
    print("Sonivox core is ready. Type a command; press Ctrl-D to exit.")
    try:
        while phrase := input("> "):
            command = parser.parse(phrase)
            print(command if command is not None else "Unrecognized command")
    except EOFError:
        print()


if __name__ == "__main__":
    main()
