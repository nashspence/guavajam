# GuavaJam release contracts and ordinary publication repositories

Maintainer-approved design direction · 5 December 2026

**Review artifact only.** This document is the controlling integration proposal, not a published spec, software implementation, approved release, or authorization to move a production repository. Integrate the decisions selectively through normal reviewed changes to the owning sources and tests. Do not merge the reference file into production `main` or the documentation work.

The integration base is [`4b530dd89f4f04ac64f30f85419a5924025e4249`](https://github.com/nashspence/guavajam/tree/4b530dd89f4f04ac64f30f85419a5924025e4249), which includes [#185](https://github.com/nashspence/guavajam/pull/185), separating source-selection qualification from published workflow evidence. The research below was performed at earlier exact pins. Reconcile with the actual current implementation before editing; [#184](https://github.com/nashspence/guavajam/pull/184) remains the separate editorial change. Preserve accepted editorial changes and do not overwrite concurrent integration work.

## Controlling decisions

- GuavaJam's own release contract is explicit, authoritative, and exhaustively accounted by machinery on its software `main`. Preserve native authorities, separate normative promises from implementation and evidence, and close the scope before replacing prior authority.
- Every documentation spec is generated from a native authoritative contract. Require `type: spec`, an appropriate explicit `spec-type`, component identity, and generated basis. No independently authored specs remain. Authored manuscripts and workflows have distinct purposes.
- Implement narrowly scoped contract-to-GuavaJam-GFM renderers. Qualify every supported profile with GuavaJam-owned tests and fixtures. Riverhog is background research only: no cross-repository checkout, fixture, import, runtime dependency, CI requirement, or migration prerequisite. Its eventual migration is independent.
- Keep derived products out of software Git history. The final citable GFM lives in a separate ordinary publication repository. Prefer one repository, one work, with the conventional public locator **`refs/heads/main`**. Do not require a GuavaJam-specific branch, default-branch indirection, dual-ref discovery, or fallback.
- Preserve signed commit identities, first-parent continuity, signer independence, release history, and old citations. A relocation is not a new publication. Do not rewrite history, create or relocate production repositories, merge, sign, issue a release, or perform live provider operations on the authority of this handoff alone.
- Keep the core publication system general-purpose. Software release qualification and typed renderers are optional/developer-side tooling; no new core work type or contract-specific reader.

## Recommendation

Build a small release-contract compiler and verifier on GuavaJam `main`. Give it a physically separated authoritative declaration layer, independent discovery of what the prepared release exposes, explicit behavioral obligations, and type-specific coverage checks. Its output should be one canonical contract package with separate conformance evidence. Narrow renderers should turn that package into ordinary GuavaJam GFM, with a checked passage locator for every reader-facing contractual fact.

Use the existing GuavaJam publication and citation model. Preserve the existing artifact isolation, provenance, external signer trust, and retained publication history checks. Put final generated GFM in a separate signed publication repository; keep expanded contract packages, audits, comparisons, and deployment outputs outside the software repository. Do not build another bespoke contract website or universal replacement contract language.

This is a credible direction for matching Riverhog's release discipline with a smaller architecture. The experiments establish important boundaries and expose an actual omission in GuavaJam's current rendering. They do not establish that the complete proposed system already exists or that all GuavaJam or Riverhog contracts are covered.

The proposed implementation must account for GuavaJam's own four currently selected distribution components and any new shipped component. Qualify native profiles with self-contained, GuavaJam-owned fixtures, chosen to exercise the supported standard and actual GuavaJam boundaries. A renderer must reject unsupported semantics until a qualified adapter exists; a successful subset must never be advertised as a complete release contract. Do not expand GuavaJam's scope to match Riverhog's interfaces.

## 1. Research basis and executed evidence

### Exact source revisions

| Repository / role | Inspected revision |
| --- | --- |
| GuavaJam software `main` | `e491e4d31f0cdf52a601c56da3bf71894ee4f4c9` |
| GuavaJam publication branch | `6b75e002553e93495f9d9e070dcae9aad6b7bbdd` |
| Riverhog software `main` | `854f747880a0540cfdd1a935f1eaed0d45bb15b3` |

The GuavaJam source checkout remained clean. Experiments used separate source copies, isolated outputs, synthetic mutations, and local fixture signatures. No tag, release, publication, or PR was created. The full qualification suites were not run. Experiments used Python 3.12.16 and host uv 0.13.9; GuavaJam pins Python 3.12.12 and uv 0.11.24. Wheel builds used the committed setuptools 80.9.0 backend, and the native GFM experiments used the pinned Pandoc 3.12.1. Those distinctions prevent research evidence from being mistaken for release qualification.

### Findings that affect the design

**A real rendering omission.** The current `parser_facts()` captures argument type and arity. The current `command_blocks()` omits them from its readable projection. Changing the actual `asset-pin --retain-until` parser action from `int` to `float` changes extracted facts while leaving rendered GFM identical. Existing fact/manifests can detect stale generation, but the readable reference still fails to express that contract change. Therefore exact generation and complete semantic projection need separate checks. See [GuavaJam reference generator][g-reference] and the inventory experiment.

**Current selected facts are a starting point, not a complete release contract.** The source inventory found four distributions, 17 core dispatch commands, seven generator commands, one extractor root, 27 recursive parser trees, 130 argument actions including help, and eight mutually exclusive groups. The current generator produces 27 GFM documents. The publication branch contains 18 independently authored `contract-*.md` documents. A search found 31 versioned `guavajam.*.vN` label candidates; these mix public formats, durable state, receipts, and caches, so 31 is not a count of public contracts.

**The Python boundary needs a deliberate decision.** The independently shipped optional Python distributions import 61 distinct names from 20 core modules. The inspected source has no `__all__` declarations. A release gate must account for these actual dependencies while distinguishing externally promised API from coordinated inter-package coupling. Simply declaring helpers private cannot make official installed consumers' dependencies disappear.

### Executed experiments

| Experiment | Executed result | What it establishes |
| --- | --- | --- |
| Source-to-artifact accounting | Built three wheels and the browser-extension ZIP; reconciled six source manifests with four release components; 12 assertions passed | Independent package/entry-point discovery can catch missing, extra, stale, duplicate, and undecided accounting, including a console script injected into actual wheel bytes |
| Installed CLI parity | Three wheels installed in a separate environment; 27 profiles / 141 action records matched across separate isolated processes; 62 imported module byte hashes matched; 27 installed help journeys passed | Packaging and parser/help parity for observed interfaces, with import origins checked; 11 main and five typed-encoder assertions passed |
| Current renderer mutation | `int` → `float` changes facts but not GFM | A readable-projection completeness gate is necessary |
| Fact-level GFM and citations | Nine CLI parameter/group records; 75 mapped element/fact identities; 77 anchors; 14 positive checks and six invalid-source rejections | Existing unmodified source validation, HTML rendering, navigation, downloads, and signed citation verification support precise generated contract passages |
| Native JSON Schema rendering | Three Riverhog resources; 816 typed schema nodes; 1,250 rendered keyword facts; 354 reference edges; 2,072 verified anchors; nine positive invariants and nine negative rejections | Bounded native traversal, exact fact coverage, pinned reference resolution, and narrow GFM rendering work on real small and large schemas |
| Riverhog coverage and discovery probes | Exact terminal partition succeeds; missing and overlapping ownership fail; title/index edits change current element IDs; three equivalent environment-read spellings are outside the detector's scope | Preserve exact coverage, improve semantic identity, and test discovery assumptions explicitly |

The artifact probe covers package roots, console entry points, versions, and extension permissions. It does not discover every CLI fact or behavioral guarantee. Installed CLI profiles were observed under an empty environment; the 141 action-record count uses a different traversal from the current reference generator's 130-action inventory. Parity between source and wheels does not independently establish intended semantics. The schema probe validates structure and exact keyword payloads, not semantic equivalence to Riverhog's runtime models. The signed citation fixtures are local tests, not accepted product releases. Full machine-readable evidence and scripts were retained in the research bundle outside Git. The results here describe those earlier executions, not new checks run on the reference PR.

## 2. Design lessons from independent research (non-normative)

Riverhog already makes several distinctions worth preserving:

1. A normative contract closure is separate from its audit record. Source locations, test associations, coverage, and executed results should not silently become public promises.
2. Discovery precedes resolution and disposition. An item must not disappear merely because the declaration author forgot it.
3. Coverage checks operate on actual terminal values and reject overlap, not just on counts of documents or sections.
4. Built artifacts are inspected in isolated environments. Installed native readouts matter more than importing a convenient source checkout.
5. Clean source, exact tool inputs, complete output file sets, and immutable released bytes are bound together.
6. Prior releases remain available independently of short-lived CI artifacts. Regenerating with today's tools is not historical verification.
7. A structural diff identifies changes; it does not authorize a changed promise or prove compatibility.

These are visible in Riverhog's [normative/audit records][r-records], [discovery and coverage][r-discovery], [installed readouts][r-readouts], and [publication verification][r-publication].

The cleaner design should avoid three weaknesses. First, outer counters derived from an already selected element list do not independently prove that discovery omitted nothing. Second, current Riverhog element identity includes display title and source pointers; a bounded probe confirmed identity changes on title-only and array-index edits. Third, bespoke rendering and publication machinery need not be rebuilt inside GuavaJam when its ordinary reader already handles signed sources and passage citations.

The environment detector probe is deliberately narrow: it detects `os.getenv(...)` and `os.environ[...]`, but not three equivalent imported/aliased spellings. This demonstrates detector scope, not an actual missing current Riverhog configuration contract. Likewise, current Riverhog main has zero tracked products under `qualification/contracts/`; source-only generation is already tested. No historical generated-bloat byte count was established. See [native discovery][r-native-discovery] and [generation tests][r-generation-tests].

## 3. Explicit authoritative contracts on main

### Separate promises, implementation, and evidence

The authoritative release contract should exist before documentation rendering. For each component, put pure contract declarations in an owning `contracts` module or equivalent native resource location. The runtime should consume those declarations at its actual public boundaries where practical. Extracting implementation observations can corroborate a promise; observing today's behavior must not automatically redefine it.

Use native formats where they already carry authority:

- `pyproject.toml` and the extension manifest for packaging and entry points.
- A separated argparse declaration layer for command grammar, defaults, choices, and relationships.
- JSON Schema for structural formats when it is genuinely the structural authority.
- OpenAPI for HTTP operations when the product has that interface.
- Explicit export/facade declarations for promised Python API.
- Small typed declarations for configuration, state transitions, and protocol messages where these are consumed by runtime code.

Do not copy these into a giant handwritten universal manifest. For existing procedural formats, factor out authoritative declarations where feasible; retain explicit behavioral obligations for constraints a schema cannot express faithfully.

A small release manifest should classify component roots, ownership, supported exposure profiles, baseline policy, and true exceptions. It should not enumerate every flag or every source file. Discover candidate roots independently by scanning all tracked packaging manifests and comparing the actual prepared artifact inventory; a manifest-omitted new package must appear as unresolved. Build-only packages still need a disposition. GuavaJam already has a handwritten project registry in `tools/workspace.py`; replace or derive overlapping data instead of introducing another registry with identical responsibilities.

An illustrative layout is:

| Location | Authored responsibility |
| --- | --- |
| `release/contract.toml` | Release roots, ownership, adapter profiles, policy, precise exceptional dispositions |
| Owning package's `contracts/` modules/resources | Native declarations used by runtime and export tooling |
| `release/obligations/` or an owning package's requirement records | Stable, scoped behavioral promises without an adequate native format |
| `tools/release_contract/` | Product-specific orchestration, accounting, comparison, and release verification |
| One optional renderer distribution | Narrow type-specific native-contract → GuavaJam GFM modules |
| Existing test areas | Conformance tests, discovery mutations, and renderer rejection fixtures |

Names are illustrative. The architectural boundaries are the recommendation; a filesystem framework is not a deliverable in itself.

### Behavioral promises need explicit authority

A behavioral obligation needs a stable ID, subject, applicability/conditions, and expected observable outcome. Examples include atomic publication, preservation of old citations, failure cleanup, retry behavior, authorization, retention, canonical encoding, and resource limits. A bounded record may contain reviewed prose. Do not create a behavioral programming language merely to avoid prose.

Keep its implementation and test bindings in evidence, separately from the normative statement. A source reference establishes an association; a test name establishes an association; an executed test supplies scoped evidence. None is automatically a proof of every quantified behavior. Machine reports should distinguish passed, failed, not executed, and unsupported evidence.

The current main policy says tests are authoritative and limits prose documentation to README/AGENTS. The proposed handoff should amend that policy deliberately: declarations define release promises; tests demonstrate conformance; release documentation is a checked projection. Before switching authority, inventory promises presently embodied only in authoritative tests and bind their contractual assertions to declarations or behavioral obligations. Explain which assertions are internal regression checks; do not turn every assertion into a public guarantee. Retain the existing authority until that migration is resolved, so a closed new registry cannot silently discard test-only promises. Keep rationale and this proposal in the handoff PR, not another large prose tree on main. Structured normative records belong with the executable contract machinery. See [AGENTS.md][g-agents].

### Complete migration scope

| Domain | What must be accounted for |
| --- | --- |
| Distribution and installation | Released components, versions, entry points, runtime/platform constraints, dependencies, package contents and licensing boundaries |
| CLI | Invocation grammar plus output shapes, exit/error behavior, side effects, and relationships among options |
| Python boundaries | Promised public imports/members and actual official cross-distribution imports, with distinct compatibility policy |
| Source and document formats | Work layout, GFM, metadata, identifiers, citations, assets, parser/serializer constraints, canonicalization |
| Configuration | Every supported environment/configuration input, defaults, precedence, accepted values, and platform applicability |
| Protocols and retained state | File/HTTP/browser handoffs, producer/consumer parity, storage formats, persistence, version transitions and migrations |
| Publication, trust, and operations | Signatures, trust policy, history retention, atomic updates, retries, failure outcomes, storage and preview privacy |
| Reader and deployment promises | Contractual routes, search/citation behavior, deployment requirements, and enforced resource/performance budgets |

Not every HTML detail or internal cache becomes a public promise. It still needs the appropriate internal/nonpublic disposition where it intersects an inventoried release boundary. Existing prose promises cannot be relabeled as guides solely to avoid migration. All 18 authored contract documents found in the research snapshot, plus any additions at integration time, must be resolved into authoritative declarations or behavioral obligations, or genuinely explanatory context with an explicit rationale. Explanatory context is not a spec; keep only necessary context in the manuscript or relevant workflow, or as owned descriptions inside a native declaration. Do not use a new prose category to conceal promises. The current publication must have zero authored specs.

## 4. Two completeness checks and an evidence gate

### Exposure → authority

Create three independently meaningful views:

1. **Exposure discovery:** first find all tracked candidate packaging roots independently of release policy, then determine what classified roots and installed artifacts actually expose—package metadata, entry points, command dispatch, official imports, configuration access points, producers/consumers, routes, and state ownership.
2. **Authority extraction:** the declaration or explicit obligation that owns each contractual exposure.
3. **Conformance observation:** what executing the prepared artifacts demonstrates about those promises.

Two traversals of one manually curated registry are not independent discovery. The first view must find a surface omitted from the second. The package experiment demonstrates this distinction by reading actual wheel entry-point metadata and detecting an injected script.

For every discovered candidate require exactly one current owned disposition: contractual, coordinated internal coupling, or a justified noncontractual/build-only surface. Block missing owners, unresolved identifiers, duplicates, stale decisions, undecided scope, unsupported constructs, and unused authority claims. Do not hide entire categories behind a broad exclusion pattern.

Exhaustiveness has an enforceable boundary: all independently discovered candidate roots are classified, every actual release artifact is reconciled, and all supported exposure mechanisms within released roots are accounted for. It is not automatic semantic understanding of arbitrary Python or JavaScript. Enforce contract-bearing access points, detect bypasses, and require explicit support for new mechanisms. Mutation tests should introduce new commands, environment access spellings, routes, exports, message fields, and components; each must become visible and unresolved until properly owned.

### Authority → readable passages

The second check must enumerate typed native contractual facts before rendering, then reconcile them against the renderer's output ledger. Every reader-facing fact needs an authoritative passage, with a valid document and anchor. Any deliberate audit-only item needs an explicit typed disposition. Every generated semantic passage must have an authority; explanatory summaries and metadata are classified separately.

Do not let the renderer prove completeness by reporting only the facts it chose to render. The ledger must be checked against independently enumerated native facts and the actual parsed GFM. A raw JSON appendix cannot excuse an incomplete readable specification.

Leaf counting alone is inadequate. For JSON Schema, `default`, `const`, `enum`, and `examples` contain literal application data. A nested key named `title` inside a default value is data, not schema prose. Conversely, schema containers such as `properties`, `$defs`, and `allOf` require typed traversal. Composition, conditions, and reference relationships are themselves facts.

### Evidence qualification

Required conformance must execute against the exact prepared artifact set. Bind test result, relevant environment/platform, tool identity, and observed scope. A referenced test or a report containing `not-executed` must never satisfy an executed-evidence requirement. Cross-distribution compatibility needs a selected artifact matrix; inspecting the core wheel alone does not qualify its optional consumers.

## 5. A small common package, native typed payloads

Use a minimal common envelope for component, semantic identity, kind/profile, and applicability. Preserve native payloads rather than translating every interface into a second schema language. Keep these logical records separate:

| Record | Contents |
| --- | --- |
| Canonical normative contract | Stable identities, scopes, native promised values, behavioral requirements, and relevant contract/profile versions |
| Audit and conformance evidence | Discovery/dispositions, owners, source bindings, artifact identities, tests actually executed, tool/environment identities, limitations |
| Rendering ledger | Typed fact → document/anchor mapping; output digests; exact exclusions; renderer version/profile |
| Final release record | Exact source/artifacts, contract/evidence digests, accepted documentation edition, baseline, compatibility decisions, independent release authorization |

Source line movement, test renaming, or audit expansion should not change the normative contract digest. A changed promise should. Define canonical encoding per typed format; preserve absent/null/suppressed values, exact literal values, and numeric semantics. Python's convenient JSON dumping is not a universal canonicalization policy.

Each native profile must define its normative-versus-documentary projection. Retain exact native payloads for rendering and full-package integrity, while comparing promises using that explicitly versioned typed projection. A display-only schema title may change the package/document hash without changing normative equality. Exclude only annotations deliberately classified as presentation; preserve normative prose as explicit obligations. Never remove every key called `title` or `description`: identically named keys inside `default`, `enum`, `const`, or `examples` are literal values and must survive. Compute the normative digest from the one native payload rather than storing another enormous flattened copy. The schema experiment tested payload preservation and document hashes, not a complete normative-diff implementation.

Keep renderers optional and outside core runtime dependencies. Start with one optional distribution containing small modules for proven types. Split distributions only when independent lifecycle or dependencies justify it. The four-component count describes today's release scope; any newly shipped renderer distribution becomes an additional governed release component, with no exemption from the same accounting. Product extractors may inspect installed product code in isolated processes; the renderer consumes inert verified input and never executes code from documentation or candidate contract data.

### Publication metadata and navigation

For this software documentation work, require every spec to be generated and covered by the exact output ownership manifest. The generator, not an editor, emits literal lowercase metadata, including `type: spec`, `spec-type` (the registered native renderer profile's meaningful kind, such as `cli`, `json-schema` or `behavior`), `component`, and `basis: generated`; use the existing version convention where relevant. Version/dialect details belong in the native payload/profile and provenance. Keep generic GuavaJam supporting-document metadata open; these are software-work qualification conventions, not a universal content taxonomy. Authored workflow metadata and recording custody remain independent.

Replace the current authored/generated-spec allowance and any old generated-fact ownership check that cannot enforce complete coverage. Do not allow a manually edited spec, a file with generated metadata alone, or a renamed old contract to satisfy the generated-only rule. Reject missing, unexpected, stale, or altered spec output and unsupported/unregistered spec types.

Remove the requirement in `check_reading_graph` that every spec be reachable from a workflow. Verify links that exist, require manuscript navigation to every published workflow, and ensure all specs are independently discoverable by the ordinary reader through metadata, contents, search, and an appropriate generated spec listing if needed. Do not manufacture workflow links for coverage. Retain the agreed concise, labeled introductions and conclusions, observed first-person command-and-observation bodies, and necessary task dependencies from #184. Preserve the distinct source-selection checks integrated in #185 without resurrecting Software and evidence as a workflow. Recheck qualification when applying those editorial changes on the migrated work.

## 6. Narrow renderer contracts

### CLI

Support a declared argparse profile. Cover argument spellings, aliases, arity, conversion, choices, default behavior, requiredness, actions, and groups. Preserve the difference between an absent converter, an explicit type, a suppressed default, and a literal value. Unknown custom actions/converters need an explicit adapter or must fail qualification. Add separately owned output, error, exit-status, and side-effect obligations; parser introspection cannot infer them.

The CLI experiment proves projection and citation mechanics, not a final public writing style. Internal `_StoreAction` class names and implementation representations should become accurate user-facing semantics in the production renderer. They must not become unexplained reader jargon.

The installed follow-up initially rejected the real `icons.normalize_site_origin` converter. Its readout then retained the qualified callable identity and exact function-source hash for parity checking. That is implementation evidence, not a specification of permitted origins or a semantic compatibility judgment. A production adapter needs explicit validation semantics and conformance evidence. Similarly, no converter, an unknown callable, null, a suppressed default, empty choices, and unrestricted choices must remain distinct typed cases.

### JSON Schema

Support named dialect/profile versions explicitly. Traverse only schema-valued positions. Preserve boolean schemas, literal values, compositions, conditions, constraints, and annotation distinctions. Resolve references against a pinned resource graph; reject missing targets. Render references as links instead of recursively expanding them. State `format` assertion/annotation policy and do not present a `default` annotation as proof of runtime insertion.

The executed profile is intentionally finite: static root IDs and JSON Pointer references, standard enumerated 2020-12 keywords, no dynamic references, nested IDs, named anchors, custom vocabularies, or unknown keywords. `$comment` is audit-only, following the JSON Schema specification. The schema renderer's strict publication profile may reject an unknown keyword even where a general validator would treat it as an annotation. See [JSON Schema Core][json-core] and [Validation][json-validation].

The real Riverhog archive-volume fixture contains `x-riverhog-extent`. It was correctly rejected. That extension distinguishes a bounded array in one volume from archive-wide growth, and Riverhog's schema is explicitly only a structural projection. Rejection is evidence of a sound boundary, not completed support. No Riverhog-specific adapter or fixture is required by this handoff. Exercise the same class of unsupported custom-vocabulary behavior with original GuavaJam-owned fixtures; a downstream product owns its own extension semantics.

The three supported resources generated 413,524 bytes of GFM. The roughly 71 KB journal schema became 379,325 bytes. Precise passages have a real size cost; this is a concrete reason to retain final publication sources separately and avoid checking their expanded coverage products into main.

These specimens are mechanical witnesses for native payload preservation, reference resolution, and addressability. They do not establish the final renderer's explanatory quality. Production templates must express each supported construct accurately, distinguish annotations from assertions, and make references and scope understandable. Merely printing a keyword's JSON value is not proof of a complete behavioral specification.

### OpenAPI and other types

Do not claim these are implemented by the experiment. When needed, use a bounded OpenAPI adapter covering operations, parameter location/style, request/response media types and status codes, security, references, and the schema dialect. Unique `operationId` helps native identity but does not replace API namespace and applicability. Qualify only declared supported profiles with GuavaJam-owned representative fixtures and installed dispatch where the GuavaJam release actually exposes those interfaces. Do not require OpenAPI support solely because Riverhog uses it. HTTP schema readout alone is not proof of service lifecycle or business behavior. See [OpenAPI 3.1.1][openapi].

A small behavioral-record renderer can render scope, conditions, and promised outcome, with precise citations and separately linked evidence. Additional configuration, Python API, and protocol renderers should be added only as migrated authoritative types require them. Unsupported types remain visible release blockers.

## 7. Stable identity and precise native citations

Separate three concepts:

- **Semantic identity:** which contractual subject/fact this is.
- **Exact content identity:** which value and bytes were accepted in this release.
- **Source/citation location:** where this fact appears in a particular signed documentation edition.

Good semantic coordinates use native keys: CLI command path plus option name; schema resource ID plus anchored node/property identity; API namespace plus operation identity; public Python import/member path; explicit behavioral requirement ID. Titles, source line numbers, incidental array order, and values must not define identity when they are not semantic.

There is an unavoidable qualification: anonymous schema array branches have no inherent persistent logical ID. The schema experiment uses resource ID plus native pointer, so branch reordering changes those identities. A production profile can require authored native anchors/labels for promises needing stronger continuity, or disclose pointer-level continuity. It must not invent a false stability guarantee.

Map each coordinate deterministically to a stable supporting-document partition and legal explicit anchor. Keep that generated map checked against actual parsed output. A changed value preserves the subject's anchor; the signed edition changes. A property rename may legitimately introduce a new identity. Old editions preserve their exact old passages.

GuavaJam already requires explicit top-level block anchors and verifies citations to actual source anchors. Its tables have table-level passage identity, and inline anchors inside table rows are not valid. Therefore summaries may be tables, but individually citable claims need separate top-level blocks. Follow the flat `content/supporting/<slug>.md` namespace, H2–H5 constraints, and 8 MiB document limit; split by stable native resources and never truncate. See [supporting GFM][g-gfm], [citation authority][g-citation], and [publication protocol][g-publication].

The CLI experiment used this semantic coordinate:

```text
cli/guavajam/publication-check/parameter/--revision/fact/required
```

Its generated anchor was:

```text
contract-e59c989e2442c60dd97f2968a306ebf66fcbdde3c415d9d4bf939514e635c859
```

Native validation resolved a link to exactly that fact. Native rendering retained its anchor, navigation selected only `required: true`, and source download preserved exact bytes. After a second locally signed edition changed the value to false, the old citation still verified the original true statement. Citation `revision` is the documentation edition commit, not the software SHA. Software provenance belongs in the release/document binding. No new viewer or citation protocol was needed.

## 8. Release sequence and exact binding

Prepare artifacts first, derive their contract package, render and accept the documentation edition, then finalize the software release record. GuavaJam currently qualifies documentation before building artifacts; this must be refactored while retaining its existing protections. See [artifact preparation][g-prepare], [artifact checks][g-artifacts], and [documentation qualification][g-qualification].

```mermaid
flowchart TD
    S["Clean software source"] --> A["Prepared release artifacts"]
    S --> X["Independent exposure discovery"]
    A --> X
    S --> C["Authoritative native declarations"]
    X --> V["Accounting and conformance"]
    C --> V
    A --> V
    V --> P["Verified contract package"]
    P --> G["Typed GFM rendering and validation"]
    G --> D["Signed documentation edition"]
    A --> R["Final release verification and record"]
    P --> R
    D --> R
```

Each final record binds the exact source revision/tree, artifact inventory and digests, canonical contract digest, audit/evidence digest, renderer/toolchain identity, complete generated file set, accepted documentation edition, prior accepted baseline, and explicit compatibility decisions. Authenticate the final release record's digest through the project's chosen release trust mechanism, including the selected baseline and compatibility decisions. A valid documentation signature cannot authorize a modified release record. Use external trust policy; a key shipped inside a candidate cannot authorize itself. Software-release authority and publication authority are distinct roles even if a maintainer holds both; no separate signing platform is implied.

Avoid hash cycles. Artifacts must not embed the final documentation commit, nor the digest of a provenance envelope that includes those same artifact hashes. Native help/docstring annotations belong in source before the build. A semantic contract digest is distinct from an artifact-bound envelope digest. The publication's compact receipt binds source/artifacts/contract plus generated file hashes; it does not hash itself or a future release record. The final release record can bind everything downstream.

For the first version, require a fresh exact documentation edition for each release candidate accepted for release. This is simpler and stronger than a general prior-document applicability system. If reuse is later needed, preserve original document provenance and add an explicit new applicability assertion; never silently rebind an old edition to new artifacts. Editorial corrections should be authenticated related editions or errata, preserving the original release-to-document association.

Working-copy previews can still exist, clearly unqualified. Final verification should regenerate or independently validate the entire expected GFM file set, reject extra/missing/changed files, verify complete-work source/link validity and rendered anchor survival, and confirm that source/artifacts remained unchanged throughout qualification.

## 9. Compatibility and historical preservation

The baseline is the previous accepted immutable release record, selected exactly. It is not a mutable `latest.json`, an expiring CI artifact, or an automatically refreshed checked-in snapshot. If there is no accepted predecessor, record an explicit initial-contract decision. If a required baseline is unavailable, qualification fails.

Diff normative changes separately from audit and presentation changes. Type-specific rules can classify supported cases, but compatibility is directional: widening accepted input differs from widening emitted output; an optional request field differs from a required field; a new CLI option differs from a changed default or stdout shape. Behavioral changes and unfamiliar native constructs must produce an explicit unclassified/review-required outcome. A clean regeneration does not authorize the difference.

Bind explicit compatibility decisions to exact old/new contract digests and affected semantic identities. Version or profile migrations in the contract machinery need their own explained mapping so a tool upgrade cannot masquerade as a product change or erase one. Retain old payloads and verify historical bytes using their recorded formats rather than rerendering them with today's tool.

Keep the actual artifacts, canonical contract, signed documentation source, final release record, and essential evidence durably available. Retain the source/tool inputs needed for justified reproduction. A hash of a deleted artifact is not preservation. Prefer one canonical payload plus compact references over repeated copies of the entire contract in every audit, page, or index.

## 10. Repository size and publication storage

There is a specific GuavaJam constraint: native source citations are to GFM committed in the signed publication Git tree. Untracked release-asset GFM does not automatically become native citable GuavaJam source. Therefore keeping generated GFM out of every Git repository would require a different publication-authority model. That is unnecessary scope for this proposal.

Use a separate publication repository. Keeping the generated material only on another branch of the software repository still grows that repository's object database. Preserve original signed commit objects and accepted first-parent ancestry during migration, together with any repository/edition routing needed for historic citations. Retaining only old GFM bytes or commits on a side branch is insufficient. Do not rewrite history to make a size report look cleaner. Verify an actual pre-migration citation and accepted publication continuity before relocating existing work.

| Storage | Retain there |
| --- | --- |
| Software main | Authored declarations, small ownership/policy records, adapter/verifier source, meaningful tests and locks |
| Temporary build/CI output | Expanded inventories, draft snapshots, audits, comparisons, generated GFM, locator maps, render checks |
| Durable software release artifacts | One canonical contract package, required evidence, compact release record, exact product artifacts and hashes |
| Separate signed publication repository | Final readable GFM, authored release narrative, compact provenance/binding receipt |
| Deployment storage | HTML, search indexes, navigation/deployment assets |

Both ignore rules and a tracked-file prohibition should prevent generated contract/output trees from entering main. Permit small deliberate regression fixtures with narrow purpose; do not commit complete regenerated product snapshots as fixtures. Avoid repeated full-fact manifests in the publication repository: current `content/guavajam-reference.json` duplicates native facts, whereas a compact binding can refer to a durably retained canonical payload.

## 11. Restore main as the conventional public publication ref

### Reason and invariant

The special publication branch was introduced to let publication history coexist independently with a software or administrative history on `main`. Revisit [#146](https://github.com/nashspence/guavajam/pull/146), [#147](https://github.com/nashspence/guavajam/issues/147), and [#151](https://github.com/nashspence/guavajam/pull/151) for the original motivation and, especially, the guarantees implemented together. The decision to separate the repositories removes the reason to impose a special branch on every ordinary work.

Adopt one explicit public locator, `refs/heads/main`, in the shared publication-ref authority. One ordinary publication repository owns one work. The branch name is not part of edition identity. Do not inspect remote HEAD to pick a different branch, auto-discover multiple refs, fall back to `refs/heads/guavajam`, or introduce another public locator setting. Keep deliberate local ref selection for verification, drafts, restoration, and historical inspection where already appropriate; that is not a second public discovery convention.

A standalone documentation repository is a publication work, not a software-specific subtype. The software repository's main remains software. If a name is needed for a rehearsal, use a disposable local repository; `nashspence/guavajam-documentation` is only an illustrative future production name, not an instruction to create it.

### One coherent change

Inventory consumers of the current publication ref/branch owner and any literal branch-name assumptions in code, tests, templates, remote fetch/refspec handling, setup, CI, documentation, and maintenance commands. Change the production convention at the owner, then remove the assumptions throughout the system. The acceptance gate is not a constant replacement or a dual-mode workaround.

| Boundary | Required result |
| --- | --- |
| Public discovery and URL-only index | Select exactly remote main; verify exact tip and first-parent accepted chain using independently supplied trust; missing/ambiguous/unavailable main fails without legacy fallback or remote-HEAD substitution. |
| Bootstrap and initialization | New ordinary work repos use main directly; no mandatory orphan publication branch or administrative-history split. Draft review/signing remains explicit; first accepted content change is a valid signed edition. |
| Co-location and attach | Remove the need for software-repository attachment/orphan initialization; retire the co-location-oriented interface as a deliberate reviewed contract change rather than silently repurpose it. Keep genuine local preview/verification features. |
| Incoming verification and privileged workflows | Preserve fail-closed verification and independent trust. An accepted publication must not become executable trusted code. Trusted workflow/tool configuration is controlled and pinned independently of the content candidate; draft or incoming source cannot supply credentials or authorize itself. If an administrative commit is needed, do not create a false edition or change content without a valid signature. |
| Asset custody and lifecycle | Use accepted main for verification, retention and retirement decisions. Preserve assets referenced by all retained accepted editions, including assets removed from the latest edition; reject unsafe deletion and stale plans. |
| Release qualification and tooling | Select the separate publication repository and its verified exact edition. Never confuse software main's commit with documentation main's commit. Update release association, source-selection, source generation, download, preview, recovery and ordinary user guidance consistently. |
| Historical access | Exact historical commit/citation verification remains available; do not let a path migration, changed hosting default, or unsigned head make an old signed edition disappear. |

Preserve the signatures, independent trust, first-parent continuity, URL-only public discovery, explicit local selection, and historical asset-retention protections established in the prior integration. Do not conflate changing the conventional ref with changing the source format or the accepted edition model.

### Migration and preservation

The GuavaJam documentation work is the first migration exercise. Before any authorized live cutover, inventory the actual current accepted tip, complete reachable ancestry (including required merge parents), accepted edition sequence, existing release associations, published citations, referenced assets and retained catalog/index checkpoints; inventory other affected publication repositories and consumers as well. Identify any branches/repositories that will intentionally remain historical rather than active. Preserve prior editorial work without rebasing accepted commits or promoting unsigned candidate content.

In a disposable Git rehearsal, transfer the original commit objects and necessary reachable objects unchanged from the publication history into a standalone repository; point its main at the exact retained accepted tip. Verify object integrity and signature results using the original external trust. Compare the original and destination first-parent chain, edition/tree identities, asset closure, citation targets and retained checkpoints. A fast-forward administrative-only change, if needed, may follow the tip only under the existing rules. Verify that old editions and a real historical citation resolve to precisely the same source bytes before and after relocation. Do not merge unrelated software/admin history into the work.

Repository URLs are continuity keys, so moving the work to a new URL is an explicit authorized relocation, not silently registering a new independent work. Verify the destination using independently supplied trust and the old accepted checkpoint before binding it to the new URL. Preserve or explicitly map old immutable locators; keep original signed objects reachable and any old URL/ref needed by existing citations available read-only. Rehearse discovery, catalog refresh, cache reuse, asset retention, and lookup of old URLs as applicable. Do not make the legacy branch a second ordinary public discovery path. If old locator preservation or checkpoint continuity cannot be achieved, stop and report the blocker rather than declare migration complete.

Stage a coordinated cutover of active repositories, readers/indexes, and trusted automation. During the migration window, avoid writes that could fork authority. Inventory and record affected refs, expected old and new tips, and a non-destructive rollback plan. Fail closed on stale checkpoints, diverged or reordered histories, missing commits/assets, unsigned or untrusted content changes, and destination identity mismatch. No force-push or destructive cleanup of old history is required. Existing legacy refs can be preserved solely as historical custody. Do not alter live repositories, services, or release records merely to qualify the design; use local fixtures and obtain separate authorization for a real cutover.

## 12. Recommended handoff scope and acceptance gates

This handoff supplies the implementation plan, controlling scope decisions, expected boundaries, and acceptance criteria. It is not permission to publish a release or perform a live migration. Make the changes in reviewed implementation work, with the existing editorial PR remaining separate.

### Implementation order

1. **Establish authority and inventory.** Classify the real four-component release, all current contract documents, promises embodied in authoritative tests, formats/state/configuration candidates, and official Python coupling. Make unresolved obligations visible. Migrate the authority policy only after resolving existing obligations, and eliminate overlapping project registries.
2. **Complete one vertical slice.** Installed CLI plus one real GuavaJam structured format and a behavioral obligation: declarations → artifacts → accounting → canonical package → type-aware diff → GFM → signed edition → exact citation/release binding. No new public-contract completeness claim yet.
3. **Migrate the remaining scope.** Add only required native profiles and renderers. Complete output/error/behavior/state/configuration/trust/reader/deployment obligations. A known unsupported public surface blocks release qualification.
4. **Qualify each supported renderer independently.** Use GuavaJam's native contracts and small original repo-local fixtures exercising the difficult cases within each declared profile: nested and referenced schema resources, literal values versus structural syntax, unsupported extensions, identity and anchor collisions, CLI custom converters/groups/defaults, and typed operation or behavioral cases where claimed. Keep fixtures and all required qualification inputs within GuavaJam's repository and its ordinary pinned dependencies. No Riverhog inputs, tests, acceptance targets or checkout dependencies. Do not claim support for profiles not exercised; do not implement unrelated profiles merely to match another product.
5. **Restore main and separate publication storage.** Implement the coherent ref convention change and standalone bootstrap; qualify the end-to-end history, trust, lifecycle, citation and migration cases in §11. Apply the documentation policy and generated-only output model to the new publication work in rehearsal.
6. **Finish release and preservation gates.** Exact immutable baseline, compatibility decisions, external trust, separate publication repository, durable artifact custody, byte/file-set reproducibility, tracked-output prohibition, and independent generated-spec discovery. The phase boundaries are review aids, not excuses to declare a partially covered release qualified.

### Required failure tests

| Mutation / condition | Expected outcome |
| --- | --- |
| Add an unowned released package, command, API, configuration input, route, or protocol field | Discovery produces an unresolved candidate; qualification fails |
| Duplicate ownership, delete a disposition, retain a stale one, or bypass the supported access mechanism | Accounting fails with the exact subject identified |
| Change a contractual fact while omitting its readable projection | Fact-to-passage reconciliation fails |
| Introduce unsupported schema vocabulary/action/type, missing resource, or ambiguous identity | Typed extraction/rendering fails; no qualified fallback dump |
| Move source, rename a display title, or reorder object maps | Normative identity/digest or output stability follows the declared invariants; no incidental identity churn |
| Change a promised value | Exact contract/document bytes change; the subject's stable anchor is retained where applicable |
| Pair documentation for one artifact set with another | Final release binding fails |
| Alter the selected baseline or compatibility decision after software-release authorization | Authenticated final-record verification fails |
| Reference tests without running required conformance | Evidence gate fails |
| Lose the accepted baseline or retained original bytes | Historical comparison/verification fails explicitly |
| Publish a later signed edition | Earlier exact citations continue to resolve to the original text |
| Move publication storage | An actual pre-migration citation verifies against original signed commits and retained accepted ancestry |
| Regenerate with identical pinned inputs in a fresh process | Canonical payload and GFM bytes/file set match |
| Track derived output under main | Repository policy gate fails |
| Add an authored spec, omit spec-type, forge generated metadata, or alter one generated byte | Exact ownership, profile and output checks fail |
| Remove an irrelevant workflow-to-spec link | Valid work remains valid; spec discoverability does not depend on a workflow link |
| Make required acceptance depend on another repository or its fixtures | Qualification boundary/policy test fails |
| Create an ordinary new publication repo | main is its publication history; draft is not mistaken for an accepted edition |
| Leave old guavajam ref present while remote main is missing | Public discovery fails; no fallback |
| Point remote HEAD at a different valid-looking branch | Public discovery still selects exactly refs/heads/main |
| Supply a changed publication tip, untrusted content commit, or destination with a different retained history | Verification/cutover fails before changing active custody |
| Remove an asset from the latest edition while an older accepted edition references it | Retention protects the asset |
| Feed publication candidate content or its modified workflow into privileged verification | Candidate cannot execute or authorize privileged work; trust remains independent |
| Add a non-content administrative commit after relocation | It does not create an edition or change historical citations |

### Definition of completion

Completion requires a closed release scope, supported exposure mechanisms, no unowned/undecided/unsupported release subjects, exact typed normative coverage, accurate passage projection, required executed artifact conformance, explicit compatibility decisions, and an immutable retained release/document association. Require generated-only specs with valid spec-type metadata, native complete-work validation and independent discoverability, repo-local renderer qualification, ordinary main publication behavior, and a signed-history relocation rehearsal. Preserve existing tests and evidence obligations or replace them with demonstrably equivalent or stronger ones. The actual implementation's pinned full relevant qualification suite must execute successfully; blocked or unexecuted required checks remain blockers. A polished specification site or zero missing counter by itself is insufficient.

The experiments make this recommendation concrete enough for a handoff. The highest remaining engineering risks are complete migration of behavioral authority, reliable exposure enforcement, native semantic support for complex types, and durable release orchestration. They are explicit acceptance work, not gaps to conceal behind generation.

## Evidence package

The previously retained research bundle `guavajam-release-contract-experiments.zip` (kept outside Git) contains scripts for six experiments, original machine-readable results, native GFM specimens, citation records, the independent Riverhog audit, and reproduction instructions. This PR does not add the bundle or generated output to the repository. Those artifacts are optional historical research evidence, not required implementation inputs or acceptance dependencies. The complete controlling proposal and acceptance criteria are in this document. Scripts are research probes, not proposed production modules. All six portable copies were rerun successfully, with 38 portability checks; preserved GFM/schema products and selected readouts matched original bytes. Local fixture citation revisions naturally change when a new ephemeral signing key is generated. Recorded evidence retains original execution paths; portable copies document changed path inputs and rerun outputs. Fresh-machine installation and a full pinned-toolchain rebuild remain unexecuted. The package excludes production repositories, virtual environments, product binaries, and private signing keys.

### Compact reproduction starting point (GuavaJam only)

For the current-renderer omission, run the following in an isolated, dependency-ready checkout at the research pin `e491e4d31f0cdf52a601c56da3bf71894ee4f4c9`. It is the core of the executed inventory probe; it deliberately mutates an in-memory parser rather than editing the repository. The expected prior result is different native facts with identical GFM. Production acceptance must invert that omission by accounting for the changed fact and rejecting any dropped projection.

```python
import sys
sys.path[:0] = ["src", "tools"]
import documentation_reference as reference
from guavajam.asset_versions import argument_parser

parser = argument_parser(prog="guavajam asset-pin")
before = reference.parser_facts(parser)
next(a for a in parser._actions if "--retain-until" in a.option_strings).type = float
after = reference.parser_facts(parser)
assert before != after
assert reference.command_blocks(before) == reference.command_blocks(after)
```

For installed parity, build the actual selected artifacts from clean source, extract package metadata and entry points independently from the artifact bytes, install them into fresh environments, and enumerate native parsers and help from those installed entry points. Compare structural/semantic identities, not just the printed help count. Inject an extra actual console script into a disposable wheel and require the independent discovery reconciliation to reject it.

For the citation vertical slice, choose a real GuavaJam CLI fact (for example, whether publication-check's --revision is required), render one explicit stable passage, publish a locally trusted signed fixture edition, generate a second edition with the fact changed at the same semantic coordinate, and verify source downloads, reader navigation, and the original citation. Test invalid or missing explicit anchors and unsupported native types. Use disposable keys, local repos, and the existing GuavaJam validator/renderer; no real publishing or external corpus is necessary.

The reference PR itself is an authored design handoff, not a tested implementation. No production CI/qualification result is claimed for this PR.

## Primary source links

[g-reference]: https://github.com/nashspence/guavajam/blob/e491e4d31f0cdf52a601c56da3bf71894ee4f4c9/tools/documentation_reference.py
[g-agents]: https://github.com/nashspence/guavajam/blob/e491e4d31f0cdf52a601c56da3bf71894ee4f4c9/AGENTS.md
[g-artifacts]: https://github.com/nashspence/guavajam/blob/e491e4d31f0cdf52a601c56da3bf71894ee4f4c9/tools/check_artifacts.py
[g-prepare]: https://github.com/nashspence/guavajam/blob/e491e4d31f0cdf52a601c56da3bf71894ee4f4c9/tools/prepare_artifacts.py
[g-qualification]: https://github.com/nashspence/guavajam/blob/e491e4d31f0cdf52a601c56da3bf71894ee4f4c9/tools/documentation_qualification.py
[g-gfm]: https://github.com/nashspence/guavajam/blob/e491e4d31f0cdf52a601c56da3bf71894ee4f4c9/src/guavajam/supporting_gfm.py
[g-citation]: https://github.com/nashspence/guavajam/blob/e491e4d31f0cdf52a601c56da3bf71894ee4f4c9/src/guavajam/publication_commit.py
[g-publication]: https://github.com/nashspence/guavajam/blob/e491e4d31f0cdf52a601c56da3bf71894ee4f4c9/src/guavajam/publication_protocol.py
[r-records]: https://github.com/nashspence/riverhog/blob/854f747880a0540cfdd1a935f1eaed0d45bb15b3/scripts/contract_atlas/records.py
[r-discovery]: https://github.com/nashspence/riverhog/blob/854f747880a0540cfdd1a935f1eaed0d45bb15b3/scripts/contract_atlas/discovery.py
[r-native-discovery]: https://github.com/nashspence/riverhog/blob/854f747880a0540cfdd1a935f1eaed0d45bb15b3/scripts/contract_discovery.py
[r-readouts]: https://github.com/nashspence/riverhog/blob/854f747880a0540cfdd1a935f1eaed0d45bb15b3/scripts/documentation_readouts.py
[r-publication]: https://github.com/nashspence/riverhog/blob/854f747880a0540cfdd1a935f1eaed0d45bb15b3/scripts/contract_atlas/publication.py
[r-generation-tests]: https://github.com/nashspence/riverhog/blob/854f747880a0540cfdd1a935f1eaed0d45bb15b3/tests/unit/test_contract_generation.py
[json-core]: https://json-schema.org/draft/2020-12/json-schema-core
[json-validation]: https://json-schema.org/draft/2020-12/json-schema-validation
[openapi]: https://spec.openapis.org/oas/v3.1.1.html
