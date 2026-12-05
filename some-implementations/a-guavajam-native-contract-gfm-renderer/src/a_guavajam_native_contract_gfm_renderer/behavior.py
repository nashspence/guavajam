"""Readable scoped promises; no implementation or test association grants authority."""
from guavajam.contracts.behavior import PROFILE, Obligation
from .common import RenderError, Fact, document, exact_fields, plain
from .cli import literal


def render_behavior(record, component, version):
    exact_fields(record, {"profile","obligations"})
    if record["profile"] != PROFILE or type(record["obligations"]) is not dict or not record["obligations"]:
        raise RenderError("unsupported or empty scoped behavioral record")
    if len(record["obligations"]) > 10_000:
        raise RenderError("behavioral record exceeds the finite profile")
    files, ledger = {}, []
    for identity,item in sorted(record["obligations"].items()):
        exact_fields(item, {"subject","conditions","outcome","parameters"})
        if type(item["conditions"]) is not list or type(item["parameters"]) is not dict:
            raise RenderError("invalid behavioral conditions or parameters")
        try:
            Obligation(identity,item["subject"],tuple(item["conditions"]),item["outcome"],
                       tuple(item["parameters"].items()))
        except (ValueError,TypeError,UnicodeError) as exc:
            raise RenderError("invalid scoped behavioral declaration") from exc
        coordinate = ("behavior",identity)
        facts = [
            Fact((*coordinate,"subject"),item["subject"],"**Subject.** " + plain(item["subject"])),
            Fact((*coordinate,"conditions"),item["conditions"],"**Applies when.** " +
                 " ".join(plain(condition) for condition in item["conditions"])),
            Fact((*coordinate,"outcome"),item["outcome"],"**Expected outcome.** " + plain(item["outcome"])),
        ]
        for key,value in sorted(item["parameters"].items()):
            facts.append(Fact((*coordinate,"parameter",key),value,
                              "**Parameter " + plain(key) + ".** " + literal(value) + "."))
        path, raw, entries = document(component,version,"behavior",("obligation",identity),identity,facts)
        files[path] = raw
        ledger.extend(entries)
    return files, ledger
