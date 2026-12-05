"""A committed proposed source, deliberately outside accepted catalogs."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class ProposedVersion:
    revision: str
    tree: str
    message: str

    def __post_init__(self):
        if any(not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{40}', value)
               for value in (self.revision, self.tree)) or not isinstance(self.message, str):
            raise ValueError('proposed source requires exact Git identities')

    def source(self):
        return {'revision': self.revision, 'tree': self.tree,
                'published': '', 'message': self.message}
