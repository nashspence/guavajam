"""Native publication selection and accepted-history promises owned by the core."""
from .behavior import Obligation,obligation_map

OBLIGATIONS=obligation_map(
    Obligation("publication.public-locator","One ordinary publication repository",
        ("Discovering the public work without an explicit local inspection selection.",),
        "Select the declared public ref. Do not let the checked-out branch, remote HEAD, a signed draft or "
        "cached objects choose another public history. Deliberate local ref or exact-commit inspection remains "
        "separate from ordinary public discovery; changing the locator does not change immutable edition identity.",
        (("public_ref","refs/heads/main"),)),
    Obligation("publication.candidate-editions","Content-changing commits on the selected history",
        ("Discovering editions from complete unmodified Git history.",),
        "A change to the committed content tree identifies a candidate edition, including changes to file modes, "
        "supporting files or asset policy. Require a trusted signature and valid source for every candidate. "
        "Work deletion, invalid source or an invalid signature fails discovery instead of silently skipping the candidate. "
        "Unchanged-content commits can advance the tip without publishing another edition."),
    Obligation("publication.first-parent-acceptance","Publication sequence and integrated branches",
        ("Accepting signed changes along the selected first-parent chain.",),
        "A signed merge accepts its integrated content once relative to its first parent. A fast-forward can accept "
        "several signed content changes. Independently verifiable signed drafts outside that first-parent sequence "
        "are not accepted editions merely because they are reachable. An unsigned merge or an unsigned content "
        "change in a fast-forward cannot bypass acceptance."),
    Obligation("publication.chronology","Signed commit messages and claimed publication dates",
        ("Presenting accepted editions and their signed commit metadata.",),
        "Preserve the commit message as opaque text. Derive the claimed publication date from the signed committer "
        "timestamp in UTC; it supplies no independent proof of time. First-parent order determines chronology, "
        "including when dates are backdated or equal."),
    Obligation("publication.checkpoint-continuity","Independently retained publication checkpoint",
        ("Refreshing a selected public history with a previous accepted catalog.",),
        "Require the previous tip to remain on the selected first-parent chain and preserve the exact ordered "
        "accepted edition prefix. Graph ancestry through a second parent is insufficient. A missing public ref "
        "fails even when its objects are cached. An unchanged-content tip may advance the checkpoint without "
        "creating an edition; failure preserves the previously accepted export."),
    Obligation("publication.independent-trust","Edition identity and consumer trust",
        ("Verifying or discovering a publication.",),
        "Use the exact signed Git commit, its committed source and independently supplied consumer trust. "
        "A repository account, tag, release, website or catalog cannot supply signer authority. "
        "The publication repository cannot authorize itself with its own key or trust policy. "
        "Snapshot verification does not itself accept a signed draft into publication history."),
)
