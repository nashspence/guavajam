"""Document-local artifact and navigation routes."""
from pathlib import PurePosixPath
import posixpath


def passage_json(view, anchor):
    """Preserve the existing document-scoped, canonical citation JSON path."""
    path = PurePosixPath(view)
    location = path.with_name('cite' if view == 'index.html' else path.stem + '.cite')
    return str(location / 'passage' / (anchor + '.json'))


def source_download(view):
    path = PurePosixPath(view)
    return str(path.with_name('source.gfm' if view == 'index.html' else path.stem + '.gfm'))


def relative_href(filename, target):
    """Lexical, deployment-independent links relative to the same reader root."""
    origin = PurePosixPath(posixpath.dirname(filename)).parts
    destination = PurePosixPath(posixpath.normpath(target)).parts
    common = 0
    while common < min(len(origin), len(destination)) and origin[common] == destination[common]:
        common += 1
    return '/'.join(['..'] * (len(origin) - common) + list(destination[common:])) or '.'


def document_contents(view):
    path = PurePosixPath(view)
    return str(path.with_name('contents.html' if view == 'index.html' else path.stem + '.contents.html'))


def passage_target(document, anchor):
    """Every verified source passage opens its document's original fragment."""
    return document['view'] + '#' + anchor
