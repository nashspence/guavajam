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
    Obligation('publication.signature-policy','Independent bounded signature policy',
        ('Verifying one immutable Git commit against caller-supplied trust.',),
        'Require the complete lowercase object identity owned by the source snapshot grammar '
        'and exactly one nonempty external SSH or GPG policy. Normalize supplied GPG '
        'fingerprints to uppercase and require each to match the declared complete grammar. '
        'Resolve an SSH allowed-signers path strictly; require a regular file outside the '
        'publication repository within the declared byte bound. Repository content cannot '
        'authorize its own publisher. Successful signature verification establishes the '
        'selected commit signer, not first-parent publication acceptance, content truth or rights.',
        (('fingerprint_pattern',r'(?:[0-9A-F]{40}|[0-9A-F]{64})'),
         ('maximum_policy_bytes',65536))),
    Obligation('publication.verifier-invocation','Caller-owned signature verification tools',
        ('Executing the verifier for the selected independent SSH or GPG policy.',),
        'Select only a declared format and program name. Locate and resolve the program '
        'through the caller environment; reject a missing verifier or an executable within '
        'the publication repository. Override repository Git verifier configuration with '
        'that exact program and the declared SSH minimum trust level. Disable replacement '
        'objects and grafts. Run verification with the declared deadline, capture diagnostics '
        'and reject nonzero status or either completed output stream above its declared byte '
        'bound. Tool errors and timeouts fail verification. GPG requires exactly one VALIDSIG '
        'fingerprint under the complete native grammar that matches independent trust; SSH '
        'success returns the declared external-policy marker rather than inferring an account.',
        (('programs',(('openpgp','gpg'),('ssh','ssh-keygen'))),('timeout_seconds',30),
         ('maximum_output_bytes',65536),('ssh_minimum_trust','fully'),
         ('ssh_signer_marker','external-ssh-allowed-signers'))),
    Obligation('publication.verified-source','Verified immutable source record',
        ('Verifying the exact signed content-changing commit and its committed source snapshot.',),
        'Read the manuscript under the shared Markdown byte bound after strict Git object and '
        'edition-shape checks. Authenticate the signer independently. Read reviewed manuscript '
        'facts, explicit anchors and supporting titles from committed bytes, never the mutable '
        'checkout. Unless explicitly disabled by the caller, validate the complete source with '
        'the pinned parser and check online asset delivery; private retention is an explicit '
        'additional request. Report at most the declared number of source-validation errors. '
        'Return exactly the declared record fields, selecting bibliography and media fields '
        'as declared. The tree is the committed content tree; published and message are signed '
        'publisher claims. Documents maps each actual reviewed source path to its own sorted '
        'explicit anchors; document_titles contains supporting titles and anchors retains the '
        'manuscript anchors. An offline record sets assets_verified false and media_verified '
        'true only when there is no declared media. Verification does not establish accepted '
        'first-parent publication, content truth or rights.',
        (('record_fields',('anchors','citation_facts','document_titles','documents','assets_verified',
            'media_verified','schema','hash_algorithm','revision','tree','published','message',
            'manuscript','signer','media')),
         ('bibliographic_fields',('title','author','authors')),
         ('media_fields',('kind','id','src','transcript')),('maximum_reported_errors',8))),
    Obligation('publication.source-citation','Exact document and passage citation',
        ('Building a source citation from a reviewed source record, including explicit provisional use.',),
        'Require the declared citation schema and hash label, the declared identity fields, '
        'bibliographic facts, and explicit documents and document_titles maps. A record without '
        'those maps is incomplete. Require selected anchors as a list. Default to the manuscript; require a selected document to '
        'exist in documents and a supplied anchor to match the declared grammar and belong '
        'to that exact document. Never substitute manuscript anchors for a supporting source. '
        'A supporting citation carries its actual document path and requires its reviewed title; '
        'a manuscript citation omits document. Include anchor only when supplied. Recommended '
        'plain text preserves ordered reviewed authors, work/supporting titles, the claimed UTC '
        'publication date and exact source locator; it is presentation rather than another '
        'identity. Explicit provisional use suppresses the claimed publication date and uses '
        'the declared unissued-source label. Building a citation does not verify its input '
        'signature or accept it into publication history.',
        (('schema','guavajam.source-citation.v1'),('hash_algorithm','sha1'),
         ('identity_fields',('schema','hash_algorithm','revision','manuscript')),
         ('anchor_pattern',r'[a-z0-9]+(?:-[a-z0-9]+)*'),
         ('provisional_label','Unissued draft source'))),
    Obligation('publication.archive-layout','Saved source archive inventory',
        ('Exporting or checking an archive for an externally selected signed source revision.',),
        'Use the declared inventory, bundle and object-directory names and inventory schema. '
        'Require a regular non-symlink UTF-8 JSON inventory within its byte bound and exactly '
        'the declared top-level fields. Require exactly the declared fields for each dependency '
        'entry, a nonnegative integer byte_count rather than a boolean, and the exact native MIME '
        'type for its source extension. The revision and manuscript must match independently '
        'verified source. Hash bundle and dependency files in declared-size chunks; the bundle '
        'digest binds source.bundle. The objects map uses the shared asset path prefix and '
        'contains exactly the deduplicated managed URLs derived from committed source, including '
        'media, posters and captions. Reject absent, extra, unsafe or changed dependencies.',
        (('schema','guavajam.source-archive.v1'),('inventory_name','ARCHIVE.json'),
         ('bundle_name','source.bundle'),('objects_directory','objects'),
         ('inventory_fields',('schema','revision','manuscript','git_bundle_sha256','objects')),
         ('object_fields',('url','sha256','byte_count','content_type')),
         ('maximum_inventory_bytes',1024*1024),('hash_chunk_bytes',65536))),
    Obligation('publication.archive-recovery','Independent offline recovery and atomic archive export',
        ('Preserving an edition or checking its saved source and managed dependencies.',),
        'Verify source against independently supplied publisher trust before export. Require a '
        'new destination outside the source checkout. Build and verify in a private staging '
        'directory under its parent and rename only after successful complete recovery checks; '
        'failure leaves no published destination. A disposable bare repository advertises only '
        'the selected revision under the ordinary publication ref, preserving all reachable '
        'parents and objects without adding unrelated local branch objects or changing source '
        'refs. Download each source-derived object with the shared native MIME, success status, '
        'full-object deadline and byte limits; stream and hash exact bytes without transcoding. '
        'Recovery takes the externally expected revision, rejects archive-contained SSH trust, '
        'verifies the bundle digest and clones into an isolated bare repository under the '
        'declared deadline. Verify signed source offline and derive its required inventory '
        'again. Require saved byte counts, SHA-256 identities, approved types and native format '
        'validation, including private-input exclusion for opaque files. Recovery does not fetch '
        'from the origin, establish the newest remote state or accept a publication history; '
        'acceptance continuity needs independent catalog evidence.',
        (('restore_timeout_seconds',60),)),
)
