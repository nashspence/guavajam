"""Provisional source identity is independent of publication verification."""
from guavajam.catalog import CatalogError
from guavajam.publication_commit import citation
from guavajam.contracts.publication import OBLIGATIONS as PUBLICATION_OBLIGATIONS


def draft_record(view):
    if view.get('preview') is not True:
        raise CatalogError('draft identity requires a provisional source view')
    return {'schema': PUBLICATION_OBLIGATIONS['publication.source-citation'].parameter('schema'), **view['canonical'],
            'documents': {source: details['anchors'] for source, details in view['documents'].items()},
            'citation_facts': view['facts'],
            'document_titles': {source: details['title'] for source, details in view['documents'].items()
                                if source != view['canonical']['manuscript']}}


def source_citation(record, *, document=None, anchor=None, provisional=False):
    result = citation(record, document=document, anchor=anchor, provisional=provisional)
    if provisional:
        result.update(provisional=True, publication=False)
    return result
