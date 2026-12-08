"""Pure command grammar; execution remains in the command implementation modules."""
from guavajam.contracts.argparse import ArgumentParser
from pathlib import Path




def extractor(prog=None):
    parser = ArgumentParser(prog=prog, description='Convert one selected ChatGPT export branch to private GFM for review and redaction.', epilog='Use the installed extractor, Git and pinned Pandoc. Provide a readable private native archive or conversations JSON; --list reports available IDs. Extraction needs a selected ID and a new .md file in an existing directory outside Git worktrees. Optional --tip selects an actual node and --metadata supplies a local literal YAML map. Review/redact before publication.')
    parser.add_argument('source', type=Path, help='private native capture/export ZIP or conversations JSON file')
    select = parser.add_mutually_exclusive_group(required=True)
    select.add_argument('--list', action='store_true', help='print IDs and titles locally as JSON lines')
    select.add_argument('--conversation', help='exact conversation ID')
    parser.add_argument('--tip', help='mapping node to use in place of current_node')
    parser.add_argument('--output', type=Path, help='new review GFM .md file outside Git worktrees')
    parser.add_argument('--metadata', type=Path, help='optional local YAML mapping of submitter-defined document metadata')
    return parser
