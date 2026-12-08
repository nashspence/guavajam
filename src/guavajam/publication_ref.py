"""Conventional public locator for the one publication hosted by a repository."""

from .contracts.publication import OBLIGATIONS

PUBLICATION_REF = OBLIGATIONS["publication.public-locator"].parameter("public_ref")
PUBLICATION_BRANCH = PUBLICATION_REF.removeprefix('refs/heads/')
