"""Argparse declarations retain which native keywords were explicitly supplied."""
import argparse


class _DeclaredArguments:
    def add_argument(self, *args, **kwargs):
        action = super().add_argument(*args, **kwargs)
        action._guavajam_declared_fields = frozenset(kwargs)
        return action

    def add_mutually_exclusive_group(self, **kwargs):
        group = _MutuallyExclusiveGroup(self, **kwargs)
        group._guavajam_declared_fields = frozenset(kwargs)
        self._mutually_exclusive_groups.append(group)
        return group


class _ArgumentGroup(_DeclaredArguments, argparse._ArgumentGroup):
    pass


class _MutuallyExclusiveGroup(_DeclaredArguments, argparse._MutuallyExclusiveGroup):
    pass


class ArgumentParser(_DeclaredArguments, argparse.ArgumentParser):
    """Use argparse semantics while retaining authored presence for native readouts."""

    def __init__(self, *args, **kwargs):
        self._guavajam_declared_fields = frozenset(kwargs)
        super().__init__(*args, **kwargs)

    def add_argument_group(self, *args, **kwargs):
        group = _ArgumentGroup(self, *args, **kwargs)
        self._action_groups.append(group)
        return group

    def add_subparsers(self, **kwargs):
        action = super().add_subparsers(**kwargs)
        action._guavajam_declared_fields = frozenset(kwargs)
        return action
