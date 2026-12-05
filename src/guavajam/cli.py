"""Installed entry point; repository commands use the caller's Git root."""
from .contracts.cli import dispatch as argument_parser, COMMANDS
import importlib
import sys


def main():
    parser = argument_parser()
    args = parser.parse_args(sys.argv[1:2])
    command = args.command
    sys.argv = [sys.argv[0] + ' ' + command, *sys.argv[2:]]
    if command == 'init':
        return importlib.import_module('.bootstrap', __package__).main()
    if command == 'resources':
        return importlib.import_module('.starters', __package__).main()
    try:
        return importlib.import_module('.' + COMMANDS[command], __package__).main()
    except (ValueError, OSError) as exc:
        parser.exit(1, str(exc) + '\n')
