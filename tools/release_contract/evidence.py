"""Reviewed evidence associations; never a replacement for normative declarations."""
from guavajam.contracts.catalog import OBLIGATIONS
from native_test_evidence import require_execution

MATRIX_SCHEMA="guavajam.artifact-matrix-evidence.v1"

CATALOG_BINDINGS = {
    "catalog.size":("test_catalog_contracts.NativeCatalogTests.test_byte_limit_covers_both_input_and_canonical_representation",),
    "catalog.message-bytes":("test_catalog_contracts.NativeCatalogTests.test_utf8_message_bound_is_measured_in_bytes_and_unencodable_text_is_rejected",),
    "catalog.calendar":("test_catalog_contracts.NativeCatalogTests.test_calendar_assertion_is_separate_from_the_schema_format_annotation",),
    "catalog.revision-uniqueness":("test_catalog_data.CatalogDataTests.test_duplicate_revisions_are_rejected_but_reused_trees_are_valid",),
    "catalog.json-members":("test_catalog_contracts.NativeCatalogTests.test_decoder_rejects_duplicate_members_and_nonfinite_tokens_before_validation",),
    "catalog.finite-json":("test_catalog_contracts.NativeCatalogTests.test_decoder_rejects_duplicate_members_and_nonfinite_tokens_before_validation",),
    "catalog.encoding":("test_catalog_contracts.NativeCatalogTests.test_serializer_consumes_its_native_encoding_declaration_without_mutating_input",),
    "catalog.accepted-prefix":("test_catalog_data.CatalogDataTests.test_retained_editions_are_an_immutable_ordered_prefix",),
    "catalog.parsing-authority":(
        "test_discovery.DiscoveryTests.test_unsigned_content_is_rejected_not_skipped_before_a_later_signed_change",
        "test_discovery.DiscoveryTests.test_first_content_can_be_the_signed_root_commit"),
}


def _behavior_observations(execution,*,component,version,bindings,scope):
    required={name for tests in bindings.values() for name in tests}
    require_execution(execution,required=required,package=component,version=version)
    return {"qualification_scope":scope,"obligations":{
        identity:{"tests":list(tests),"status":"passed"} for identity,tests in sorted(bindings.items())}}


def catalog_observations(execution,*,version):
    if CATALOG_BINDINGS.keys() != OBLIGATIONS.keys():
        raise ValueError("catalog behavior evidence associations are missing or stale")
    return _behavior_observations(execution,component="guavajam",version=version,
        bindings=CATALOG_BINDINGS,scope="catalog-behavior-observations")


S3_BINDINGS={
    "storage.s3-configuration":(
        "test_s3_config_contract.S3ConfigurationContractTests.test_required_keys_choices_and_string_shapes_follow_the_owned_schema",
        "test_s3_config_contract.S3ConfigurationContractTests.test_optional_defaults_and_enabled_interpretation_are_native_runtime_inputs",
        "test_s3_config_contract.S3ConfigurationContractTests.test_mapping_selection_ignores_unrelated_keys_environment_and_storage_without_mutation",
        "test_s3_config_contract.S3ConfigurationContractTests.test_write_only_credentials_never_appear_in_configuration_repr_or_validation_errors",
        "test_s3_config_contract.S3ConfigurationContractTests.test_explicit_values_round_trip_without_inventing_unselected_capabilities",
    ),
    "storage.s3-endpoint":(
        "test_s3_config_contract.S3ConfigurationContractTests.test_endpoint_boundary_and_controlled_native_scheme_change_are_consumed",
    ),
    "storage.s3-capability-dependency":(
        "test_s3_config_contract.S3ConfigurationContractTests.test_capability_dependency_and_a_controlled_native_requirement_change_are_consumed",
    ),
}


def s3_configuration_observations(execution,*,version):
    from guavajam.contracts.s3 import OBLIGATIONS
    if S3_BINDINGS.keys()!=OBLIGATIONS.keys():
        raise ValueError("S3 configuration evidence associations are missing or stale")
    return _behavior_observations(execution,component="guavajam",version=version,
        bindings=S3_BINDINGS,scope="s3-configuration-behavior-observations")


PUBLICATION_BINDINGS={
    "publication.public-locator":(
        "test_publication_contracts.NativePublicationTests.test_locator_parameter_drives_shared_ref_branch_and_local_initialization",
        "test_publication_authority.PublicationAuthorityTests.test_default_authority_ignores_software_checkout_and_signed_drafts",
        "test_selected_publication_history.PublicationRefTests.test_exact_ref_relocation_preserves_checkpoint_and_edition_identity",
    ),
    "publication.candidate-editions":(
        "test_discovery.DiscoveryTests.test_unsigned_content_is_rejected_not_skipped_before_a_later_signed_change",
        "test_discovery.DiscoveryTests.test_content_mode_supplement_and_asset_policy_changes_are_editions",
        "test_discovery.DiscoveryTests.test_content_deletion_is_rejected",
        "test_discovery.DiscoveryTests.test_invalid_manuscript_is_not_discoverable_even_with_a_trusted_signature",
    ),
    "publication.first-parent-acceptance":(
        "test_discovery.DiscoveryTests.test_side_branch_drafts_are_not_published_by_being_reachable",
        "test_discovery.DiscoveryTests.test_unsigned_merge_of_signed_content_is_rejected",
        "test_discovery.DiscoveryTests.test_fast_forward_preserves_individual_signed_editions",
        "test_discovery.DiscoveryTests.test_fast_forward_of_unsigned_drafts_is_not_a_publication_shortcut",
    ),
    "publication.chronology":(
        "test_discovery.DiscoveryTests.test_messages_are_opaque_even_when_they_look_like_old_protocol_trailers",
        "test_discovery.DiscoveryTests.test_commit_date_is_utc_and_never_controls_chronology",
    ),
    "publication.checkpoint-continuity":(
        "test_discovery.DiscoveryTests.test_independently_retained_tip_and_exact_editions_are_preserved",
        "test_discovery.DiscoveryTests.test_accepted_tip_cannot_be_demoted_into_second_parent_ancestry",
        "test_selected_publication_history.PublicationRefTests.test_missing_selected_ref_preserves_export_without_falling_back",
        "test_selected_publication_history.PublicationRefTests.test_non_content_tip_advances_checkpoint_without_creating_an_edition",
    ),
    "publication.independent-trust":(
        "test_discovery.DiscoveryTests.test_trust_cannot_be_asserted_by_the_source_repository",
        "test_discovery.DiscoveryTests.test_one_work_needs_no_registry_declared_version_or_view",
        "test_discovery.DiscoveryTests.test_side_branch_drafts_are_not_published_by_being_reachable",
    ),
}


def publication_observations(execution,*,version):
    from guavajam.contracts.publication import OBLIGATIONS
    if PUBLICATION_BINDINGS.keys()!=OBLIGATIONS.keys():
        raise ValueError("publication evidence associations are missing or stale")
    return _behavior_observations(execution,component="guavajam",version=version,
        bindings=PUBLICATION_BINDINGS,scope="publication-history-behavior-observations")


SOURCE_BINDINGS={
    'source.abstract':(
        'test_source_contracts.NativeSourceContractTests.test_shared_abstract_byte_bound_is_consumed_without_character_count_substitution',
        'test_bibliography.SourceBibliographyTests.test_optional_values_have_narrow_types_and_explicit_bounds',
        'test_supporting_metadata.MetadataSourceTests.test_reviewed_title_and_optional_abstract_are_bounded_and_unambiguous',
    ),
    'source.markdown-bytes':(
        'test_source_contracts.NativeSourceContractTests.test_shared_markdown_byte_bound_is_used_by_source_and_supporting_reads',
        'test_supporting_gfm.GFMSourceTests.test_narrow_source_rejects_unsafe_dangling_duplicate_and_implicit_anchors',
    ),
    'source.text-encoding':(
        'test_source_contracts.NativeSourceContractTests.test_source_encoding_rejects_noncanonical_text_and_consumes_prohibited_codepoints',
    ),
    'supporting.frontmatter':(
        'test_source_contracts.NativeSourceContractTests.test_frontmatter_consumes_permitted_fields_and_utf8_title_bound',
        'test_supporting_metadata.MetadataSourceTests.test_document_identity_is_plain_metadata_separate_from_submitter_labels',
        'test_supporting_metadata.MetadataSourceTests.test_reviewed_title_and_optional_abstract_are_bounded_and_unambiguous',
        'test_supporting_metadata.MetadataSourceTests.test_free_form_metadata_is_optional_with_a_reviewed_document_title',
    ),
    'supporting.literal-metadata':(
        'test_source_contracts.NativeSourceContractTests.test_literal_metadata_consumes_cardinality_and_input_byte_bounds',
        'test_supporting_metadata.MetadataSourceTests.test_free_form_labels_order_scalar_spellings_and_lists_survive_without_pandoc_semantics',
        'test_supporting_metadata.MetadataSourceTests.test_dense_metadata_retains_64_ordered_fields_and_no_implicit_semantics',
        'test_supporting_metadata.MetadataSourceTests.test_unsafe_ambiguous_or_complex_yaml_is_rejected_without_dumping_values',
    ),
    'supporting.paths':(
        'test_source_contracts.NativeSourceContractTests.test_flat_addresses_and_same_edition_references_consume_their_native_parameters',
    ),
    'supporting.passages':(
        'test_gfm_source_contract.SourceContractTests.test_every_top_level_content_block_requires_its_own_explicit_anchor',
        'test_gfm_source_contract.SourceContractTests.test_lists_and_quotes_are_cited_as_whole_composites',
        'test_supporting_metadata.MetadataSourceTests.test_metadata_has_its_own_explicit_composite_anchor',
        'test_supporting_gfm.GFMSourceTests.test_narrow_source_rejects_unsafe_dangling_duplicate_and_implicit_anchors',
    ),
    'supporting.outline':(
        'test_source_contracts.NativeSourceContractTests.test_outline_bound_is_consumed_and_headingless_body_remains_valid',
        'test_gfm_source_contract.SourceContractTests.test_supporting_heading_skips_name_the_anchor_and_expected_level',
        'test_gfm_source_contract.SourceContractTests.test_quotation_heading_scopes_reset_without_changing_the_author_outline',
    ),
    'supporting.links':(
        'test_source_contracts.NativeSourceContractTests.test_link_targets_preserve_empty_self_links_and_reject_missing_or_implicit_fragments',
        'test_validate_sources.StrictSourceTests.test_supporting_links_resolve_only_to_tracked_documents_and_explicit_anchors',
        'test_supporting_gfm.GFMSourceTests.test_narrow_source_rejects_unsafe_dangling_duplicate_and_implicit_anchors',
        'test_assets.SourceAssetTests.test_remote_inline_and_reference_images_offline',
    ),
    'supporting.raw-forms':(
        'test_source_contracts.NativeSourceContractTests.test_tooltip_character_bound_is_consumed_without_allowing_extra_markup',
        'test_supporting_gfm.GFMSourceTests.test_tooltips_are_balanced_title_only_literal_data',
        'test_supporting_metadata.MetadataSourceTests.test_metadata_markers_cannot_be_forged_in_authored_html_and_later_yaml_is_not_silently_consumed',
    ),
    'supporting.semantic-time':(
        'test_source_contracts.NativeSourceContractTests.test_semantic_time_offset_bounds_are_consumed_while_unknown_zones_remain_invalid',
        'test_gfm_source_contract.SourceContractTests.test_semantic_time_is_exact_bounded_and_has_no_extra_attributes',
        'test_gfm_source_contract.SourceContractTests.test_timestamp_precision_and_explicit_timezones_remain_authoritative',
    ),
    'supporting.quoted-responders':(
        'test_source_contracts.NativeSourceContractTests.test_external_credit_line_and_label_bounds_are_both_consumed',
        'test_gfm_source_contract.SourceContractTests.test_author_is_plain_and_only_external_quotations_are_credited',
        'test_gfm_source_contract.SourceContractTests.test_responder_quote_preserves_nested_quotation_and_source_ids',
        'test_gfm_source_contract.SourceContractTests.test_external_credit_is_one_reviewed_entity_not_a_field_list',
    ),
}


def source_observations(execution,*,version):
    from guavajam.contracts.source import OBLIGATIONS
    if SOURCE_BINDINGS.keys()!=OBLIGATIONS.keys():
        raise ValueError("source contract evidence associations are missing or stale")
    return _behavior_observations(execution,component="guavajam",version=version,
        bindings=SOURCE_BINDINGS,scope="source-format-behavior-observations")


ORIGIN_BINDINGS={
    "presentation.site-origin":(
        "test_origin_contract.OriginContractTests.test_runtime_normalization_consumes_the_declared_default_ports_and_origin_paths",
        "test_origin_contract.OriginContractTests.test_invalid_boundaries_and_nonorigin_locations_are_rejected",
        "test_origin_contract.OriginContractTests.test_the_actual_argparse_boundary_applies_conversion_and_reports_invalid_input",
    ),
}


def origin_observations(execution,*,version):
    from workspace import GENERATOR_NAME
    return _behavior_observations(execution,component=GENERATOR_NAME,version=version,
        bindings=ORIGIN_BINDINGS,scope="presentation-origin-behavior-observations")


DISPATCH_BINDINGS={
    "presentation.cli-dispatch":(
        "test_cli_dispatch.CliDispatchTests.test_named_routes_consume_the_native_command_table_and_forward_remaining_arguments",
        "test_cli_dispatch.CliDispatchTests.test_implicit_and_explicit_default_reach_the_same_native_parser_and_renderer",
        "test_cli_dispatch.CliDispatchTests.test_default_selection_consumes_the_native_parameter_instead_of_a_hard_coded_command",
        "test_cli_dispatch.CliDispatchTests.test_invalid_and_help_invocations_exit_before_rendering_or_importing_commands",
    ),
}


def dispatch_observations(execution,*,version):
    from workspace import GENERATOR_NAME
    return _behavior_observations(execution,component=GENERATOR_NAME,version=version,
        bindings=DISPATCH_BINDINGS,scope="presentation-dispatch-behavior-observations")



def verify_matrix(matrix,*,inventory,required_components,expected_sources,expected_tools,expected_observations):
    """Check retained observations against independently selected artifacts and source."""
    from guavajam.contracts.encoding import PROFILE,canonical,digest
    if (type(matrix) is not dict or matrix.keys() != {"schema","encoding","qualification_scope","artifacts",
            "artifact_set_sha256","tool_inputs","native_observations","executions"}
            or matrix["schema"] != MATRIX_SCHEMA
            or matrix["encoding"] != PROFILE or matrix["qualification_scope"] != "isolated-distributions"
            or matrix["artifacts"] != inventory
            or matrix["artifact_set_sha256"] != digest(canonical(inventory))
            or matrix["native_observations"] != expected_observations):
        raise ValueError("artifact evidence is not bound to the exact selected inventory")
    if (not required_components or type(matrix["executions"]) is not dict
            or matrix["executions"].keys() != set(required_components)
            or expected_sources.keys() != set(required_components)
            or type(matrix["tool_inputs"]) is not dict or not matrix["tool_inputs"] or matrix["tool_inputs"] != expected_tools):
        raise ValueError("artifact matrix has missing or unowned required executions")
    observed=matrix["native_observations"]
    if observed:
        from .authentication import sha256
        from workspace import CONTRACT_RENDERER_NAME
        if (type(observed) is not dict or observed.keys()!={"sha256","components"}
                or type(observed["components"]) is not dict or not observed["components"]):
            raise ValueError("installed native observations are missing or unowned")
        sha256(observed["sha256"])
        for owner,item in observed["components"].items():
            observer=CONTRACT_RENDERER_NAME if owner=="guavajam" else owner
            if (type(item) is not dict or item.keys()!={"sha256","observer","installed"}
                    or observer not in matrix["executions"] or item["observer"]!=observer
                    or item["installed"]!=matrix["executions"][observer]["installed"]):
                raise ValueError("native observation came from another runtime matrix")
            sha256(item["sha256"])
    for component,execution in matrix["executions"].items():
        fields={"installed","sdist_content_parity","installed_smoke","test_execution"}
        if component == "guavajam":
            fields.update(("catalog_observations","s3_configuration_observations","publication_observations","source_observations"))
        from workspace import GENERATOR_NAME
        if component == GENERATOR_NAME:fields.update(("origin_observations","dispatch_observations"))
        if (type(execution) is not dict or execution.keys() != fields
                or execution["sdist_content_parity"] != "passed" or execution["installed_smoke"] != "passed"):
            raise ValueError("selected artifact checks were not executed successfully")
        selected={name:item for name,item in inventory.items() if item["component"] in {"guavajam",component}
                  and item["format"] == "wheel"}
        own=[item for item in selected.values() if item["component"] == component]
        core=[item for item in selected.values() if item["component"] == "guavajam"]
        if len(own) != 1 or len(core) != 1 or sorted(execution["installed"]) != sorted(selected):
            raise ValueError("runtime evidence selected a different installed artifact matrix")
        observed=execution["test_execution"]
        require_execution(observed,required=set(observed["tests"]),package=component,version=own[0]["version"])
        if observed["source_inputs"] != expected_sources[component]:
            raise ValueError("test source identity differs from independently selected evidence inputs")
        if component == "guavajam" and execution["catalog_observations"] != catalog_observations(observed,version=own[0]["version"]):
            raise ValueError("catalog observation bindings are stale or changed")
        if component == "guavajam" and execution["s3_configuration_observations"] != s3_configuration_observations(observed,version=own[0]["version"]):
            raise ValueError("S3 configuration observation bindings are stale or changed")
        if component == "guavajam" and execution["publication_observations"] != publication_observations(observed,version=own[0]["version"]):
            raise ValueError("publication observation bindings are stale or changed")
        if component == "guavajam" and execution["source_observations"] != source_observations(observed,version=own[0]["version"]):
            raise ValueError("source format observation bindings are stale or changed")
        if component == GENERATOR_NAME and execution["origin_observations"] != origin_observations(observed,version=own[0]["version"]):
            raise ValueError("origin converter observation bindings are stale or changed")
        if component == GENERATOR_NAME and execution["dispatch_observations"] != dispatch_observations(observed,version=own[0]["version"]):
            raise ValueError("generator dispatch observation bindings are stale or changed")
    return matrix



def read_bundle(directory):
    """Read one complete retained evidence set; this alone grants no authority."""
    from pathlib import Path
    from guavajam.contracts.encoding import decode,digest,canonical
    root=Path(directory).expanduser().absolute()
    if root.resolve()!=root or not root.is_dir():
        raise ValueError("retained evidence requires a canonical directory")
    def read(name):
        path=root/name
        if path.is_symlink() or not path.is_file():
            raise ValueError("retained evidence is not a regular owned file")
        with path.open("rb") as stream:
            raw=stream.read(16*1024*1024+1)
        return decode(raw,maximum=16*1024*1024),raw
    matrix,_=read("MATRIX.json")
    if (type(matrix) is not dict or matrix.get("schema")!=MATRIX_SCHEMA
            or matrix.get("encoding")!="guavajam.contract-json.v1"
            or matrix.get("qualification_scope")!="isolated-distributions"
            or type(matrix.get("native_observations")) is not dict):
        raise ValueError("unsupported retained matrix evidence")
    native=matrix["native_observations"]
    expected={"MATRIX.json"}|({"CONTRACT.json"} if native else set())
    if {path.name for path in root.iterdir()}!=expected:
        raise ValueError("retained evidence set contains missing or unowned files")
    contract=None
    if native:
        contract,raw=read("CONTRACT.json")
        if (type(native) is not dict or native.keys()!={"sha256","components"}
                or digest(raw)!=native["sha256"]
                or native_observation(contract,matrix["artifacts"])!=native):
            raise ValueError("retained contract differs from the installed native observation")
    return matrix,contract


def artifact_inventory(records):
    """One file identity projection for installed and complete artifact inventories."""
    result={}
    for item in records:
        if item.filename in result:
            raise ValueError("duplicate prepared artifact filename")
        result[item.filename]={"component":item.name,"version":item.version,
                               "format":item.format,"sha256":item.sha256}
    return dict(sorted(result.items()))


def tool_inputs(root):
    """Derive verifier inputs from tracked tools and build policy, never a candidate manifest."""
    from .scope import tracked_paths
    from native_test_evidence import hash_inputs
    selected={name for name in tracked_paths(root) if name.startswith(("tools/","release/"))
              or name in {"mise.toml","uv.lock","pyproject.toml"}}
    return hash_inputs(root,selected)


def native_observation(payload,inventory):
    """Bind each component's native bytes to its exact isolated observer environment."""
    from workspace import CONTRACT_RENDERER_NAME
    from guavajam.contracts.encoding import canonical,digest
    if (type(payload) is not dict or type(payload.get("components")) is not dict
            or not payload["components"]):
        raise ValueError("native observation requires owned component records")
    wheels={}
    for name,item in inventory.items():
        if item["format"]!="wheel":continue
        if item["component"] in wheels:
            raise ValueError("ambiguous native observation wheel owner")
        wheels[item["component"]]=name
    components={}
    for name,record in payload["components"].items():
        observer=CONTRACT_RENDERER_NAME if name=="guavajam" else name
        if (name not in wheels or observer not in wheels or "guavajam" not in wheels
                or type(record) is not dict or record.keys()!={"version","native"}
                or type(record["native"]) is not list or not record["native"]
                or record["version"]!=inventory[wheels[name]]["version"]):
            raise ValueError("native applicability differs from the prepared component environment")
        selected=[wheels["guavajam"]]
        if observer!="guavajam":selected.append(wheels[observer])
        components[name]={"sha256":digest(canonical(record)),"observer":observer,"installed":selected}
    return {"sha256":digest(canonical(payload)),"components":components}
