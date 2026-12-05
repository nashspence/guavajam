"""Check real browser PDFs with an independent text/layout engine."""
from pathlib import Path
import hashlib
import fitz

def verify(directory,fixture):
    for name in ('index','note','lantern-current'):
        for paper,width,height in [('A4',595.28,841.89),('Letter',612,792)]:
            path=Path(directory)/(name+'-'+paper+'.pdf')
            with fitz.open(path) as document:
                assert len(document)>0,path.name
                text=''.join(page.get_text() for page in document)
                source='content/manuscript.md' if name=='index' else 'content/supporting/'+name+'.md'
                source_bytes=(Path(fixture['root']).parent/'source'/source).read_bytes()
                compact=''.join(text.split())
                for expected in ('Git commit',fixture['revision'],'Source path',source,
                                 'Source SHA-256',hashlib.sha256(source_bytes).hexdigest(),'Draft source identity'):
                    assert ''.join(expected.split()) in compact,(path.name,expected)
                if name=='index':
                    raster_sizes={(image[2],image[3]) for page in document for image in page.get_images(full=True)}
                    assert (1200,600) in raster_sizes,(path.name,'source image missing from print')
                    code_pages=[page.number for page in document if 'pagination line' in page.get_text()]
                    assert len(code_pages)>1,(path.name,'long code did not paginate')
                    for expected in ('def identity(value):','return value','# pagination line 0','# pagination line 79','# listing ends here'):
                        assert ''.join(expected.split()) in compact,(path.name,'missing code',expected)
                    assert 'Download code' not in text,(path.name,'interactive code action printed')
                    for expected in ('Recording transcript','Qualification movie','Qualification image','A large blue rectangle occupies the figure.','Column 11','Table 2'):
                        assert ''.join(expected.split()) in ''.join(text.split()),(path.name,expected)
                if name=='note':
                    for marker in ('99.', '100.'):
                        assert marker in text,(path.name,'missing ordered-list marker',marker)
                if name=='lantern-current':assert len(text)>20000,path.name
                for page in document:
                    assert abs(page.rect.width-width)<2 and abs(page.rect.height-height)<2,path.name
                    for word in page.get_text('words'):
                        assert word[0]>=-1 and word[1]>=-1 and word[2]<=page.rect.width+1 and word[3]<=page.rect.height+1,(path.name,page.number,'clipped text')
    # Native outside markers have no DOM box. An independent PDF engine
    # checks their actual ink positions with enlarged, spaced text as well.
    path=Path(directory)/'note-enlarged-A4.pdf'
    with fitz.open(path) as document:
        text=''.join(page.get_text() for page in document)
        for marker in ('99.', '100.', '123456789.'):
            assert marker in text,(path.name,'missing enlarged ordered-list marker',marker)
        for page in document:
            for word in page.get_text('words'):
                assert word[0]>=-1 and word[1]>=-1 and word[2]<=page.rect.width+1 and word[3]<=page.rect.height+1,(path.name,page.number,'clipped enlarged text',word[4])
    print('Six A4/Letter PDFs retain source identity, transcript, wide-table content and bounded text.')
    print('Enlarged-text PDF retains native ordered-list markers and bounded ink.')
