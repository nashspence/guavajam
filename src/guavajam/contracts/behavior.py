"""Scoped promises with stable identities; implementation/test bindings live elsewhere."""
from dataclasses import dataclass
import re

PROFILE = "guavajam.behavior.v1"


@dataclass(frozen=True)
class Obligation:
    identifier: str
    subject: str
    conditions: tuple[str, ...]
    outcome: str
    parameters: tuple[tuple[str, object], ...] = ()

    def __post_init__(self):
        if (type(self.identifier) is not str or not re.fullmatch(r"[a-z][a-z0-9-]*(?:[.][a-z][a-z0-9-]*)+", self.identifier)
                or any(type(v) is not str or not v.strip() or len(v.encode("utf-8")) > 32768
                       for v in (self.subject, self.outcome))
                or type(self.conditions) is not tuple or not self.conditions
                or any(type(v) is not str or not v.strip() or len(v.encode("utf-8")) > 32768
                       for v in self.conditions)
                or type(self.parameters) is not tuple
                or any(type(pair) is not tuple or len(pair) != 2 or type(pair[0]) is not str or not pair[0]
                       for pair in self.parameters)
                or len({key for key, _ in self.parameters}) != len(self.parameters)):
            raise ValueError("invalid scoped behavioral obligation")

    def parameter(self, name):
        return dict(self.parameters)[name]



def obligation_map(*records):
    if any(not isinstance(record, Obligation) for record in records):
        raise ValueError("behavioral declarations require scoped obligations")
    result = {record.identifier: record for record in records}
    if len(result) != len(records):
        raise ValueError("duplicate behavioral obligation identity")
    return result
