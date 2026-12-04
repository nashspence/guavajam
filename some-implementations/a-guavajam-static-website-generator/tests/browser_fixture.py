"""Build real copied-starter, supporting and native-media browser qualification views."""
from pathlib import Path
import base64,hashlib,json,subprocess,os
from a_guavajam_static_website_generator.renderer import render
from guavajam_test_support.media_fixture import video,audio
from PIL import Image
from guavajam_test_support import FIXTURES, RESOURCES
ROOT=Path(__file__).resolve().parents[1]
ORIGIN='https://media.example.test'


def make_fixture(directory):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    repo=directory/'source';repo.mkdir();work=repo/'content';(work/'supporting').mkdir(parents=True);(work/'assets').mkdir()
    def git(*args):return subprocess.check_output(['git',*args],cwd=repo,stderr=subprocess.PIPE).decode().strip()
    for args in [('init','-q','-b','guavajam'),('config','user.name','Fixture'),('config','user.email','fixture@example.org')]:git(*args)
    (repo/'content/asset-policy.json').write_text(json.dumps({'origin':ORIGIN}))
    source=(RESOURCES / 'templates/work/manuscript.md').read_text()
    import re
    source=re.sub(r'https://media\.example\.org/sha256/[^\s]+\.svg','assets/preview.svg',source)
    (work/'assets/preview.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50" viewBox="0 0 100 50"><rect width="50" height="25" fill="navy"/></svg>\n')
    (work/'supporting/note.md').write_text((RESOURCES / 'templates/work/supporting/note.md').read_text())
    for branch in ('current','alternate'):
        (work/'supporting'/('lantern-'+branch+'.md')).write_text((FIXTURES/'chatgpt'/('lantern-'+branch+'.gfm.md')).read_text())
    with (work/'supporting/note.md').open('a') as stream:
        stream.write('\n<a name="time"></a>\n\n*<time datetime="2026-11-08T14:00:00Z">8 Nov 2026 · 14:00 UTC</time>*\n\n<a name="quote" data-guavajam-speaker="assistant"></a>\n\n> <a name="quote-heading"></a>\n>\n> ## Quoted heading\n>\n> <a name="quote-body"></a>\n>\n> A quoted paragraph with an independently citable element.\n\n— gpt-6-thinking (max effort)\n')
    with (work/'supporting/note.md').open('a') as stream:
        stream.write("\n<a name=\"numbered-passage\"></a>\n\n24. A substantial numbered passage.\n\n    Invoke this:\n\n    ```bash\n    echo example\n    ```\n\n    Expect exit code 0:\n\n    > ```text\n    > example\n    > ```\n\n    Notice the effects of:\n\n    - A nested argument list.\n    - Another argument.\n\n<a name=\"ordinary-numbered-list\"></a>\n\n1. First ordinary item.\n2. Second ordinary item.\n\n<a name=\"ordinary-single-item\"></a>\n\n1. A short single item.\n\n<a name=\"ordinary-bullet-list\"></a>\n\n- A bullet.\n- Another bullet.\n\n<a name=\"quoted-numbered-list\"></a>\n\n> 1. A quoted item.\n>\n>    Its second paragraph.\n")
    with (work/'supporting/note.md').open('a') as stream:
        stream.write("\n<a name=\"adaptive-indent-list\"></a>\n\n- First level.\n  - Second level.\n    - Third level.\n      - Fourth level.\n        - Fifth level.\n\n          ```python\n          if ready:\n              run()\n          ```\n\n<a name=\"adaptive-indent-counter\"></a>\n\n99. First item.\n100. Second item.\n")
    with (work/'supporting/note.md').open('a') as stream:
        for number in (1, 2, 3, 9, 10, 99, 100, 123456789):
            stream.write(f'\n<a name="numbered-step-{number}"></a>\n\n{number}. '
                         'A separately citable observation with `2ba6730bc64a1bea2b0a9a628f614a6ad6303610` '
                         'and enough prose to wrap on a narrow reading surface.\n')
    assets={}
    def asset(name,raw,mime):
        digest=hashlib.sha256(raw).hexdigest();key='/sha256/'+digest+'.'+name.rsplit('.',1)[1]
        assets[key]={'body':base64.b64encode(raw).decode(),'mime':mime};return ORIGIN+key
    media=directory/'media';media.mkdir()
    movie=asset('clip.mp4',video(media/'clip.mp4'),'video/mp4');sound=asset('sound.mp3',audio(media/'sound.mp3'),'audio/mpeg')
    Image.new('RGB',(64,36),(20,80,120)).save(media/'poster.png');poster=asset('poster.png',(media/'poster.png').read_bytes(),'image/png')
    track=asset('captions.vtt',b'WEBVTT\n\n00:00:00.000 --> 00:00:01.500\nA short synthetic qualification recording.\n','text/vtt')
    for ident,spec in [('movie',{'kind':'video','src':movie,'poster':poster,'captions':track,'language':'en','label':'English'}),('sound',{'kind':'audio','src':sound})]:
        transcript='transcript' if ident=='movie' else 'audio-transcript'
        declaration={'id':ident,'title':'Qualification '+ident,'transcript':'#'+transcript,**spec}
        source+='\n<a id="'+ident+'"></a>\n## '+ident.title()+'\n\n```guavajam-media\n'+json.dumps(declaration,indent=2)+'\n```\n'
        label, description = ('Recording transcript', 'A short synthetic recording contains silence and changing color. The caption describes the qualification scene.') if ident=='movie' else ('Audio transcript', 'A short synthetic sound recording for native playback qualification.')
        source+='\n<a id="'+transcript+'"></a>\n## '+label+'\n\n'+description+'\n'
        if ident=='movie':
            source+='\n~~~python\nvalue = 42\nprint(value)\n~~~\n'
    Image.new('RGB',(1200,600),(45,90,130)).save(media/'figure.png')
    figure=asset('figure.png',(media/'figure.png').read_bytes(),'image/png')
    source+='\n<a id="image-figure"></a>\n## Figure\n\n![A blue rectangle]('+figure+' "Qualification image")\n\n[Visual description](#image-words)\n\n<a id="image-words"></a>\n### Image description\n\nA large blue rectangle occupies the figure.\n\n~~~\nwidth: 1200\nheight: 600\n~~~\n'
    source+='\n<a id="small-figure"></a>\n## Small figure\n\n![A small SVG rectangle](assets/preview.svg)\n'
    source+='\n<a id="wide"></a>\n## Wide structures\n\n```python\nlong_identifier = "'+'x'*240+'"\n```\n\n'
    source+='| '+' | '.join('Column '+str(i) for i in range(12))+' |\n| '+' | '.join('---' for _ in range(12))+' |\n| '+' | '.join('A long measured value' for _ in range(12))+' |\n\n: Table 2 — Wide measurements\n'
    code_payload='def identity(value):\n    """A selectable, statically highlighted listing."""\n    return value\n'
    code_payload+='\n'.join('# pagination line '+str(i) for i in range(80))+'\n# listing ends here\n'
    source+='\n<a id="code-listing"></a>\n## Code listing\n\n~~~python\n'+code_payload+'~~~\n'
    (work/'manuscript.md').write_text(source)
    git('add','-A');git('commit','-qm','Qualification source')
    sha=git('rev-parse','HEAD')
    output=directory/'view';render(repo,sha,output,preview=True)
    from a_guavajam_static_website_generator.preview import build_preview
    from guavajam.asset_versions import pin_key
    from guavajam.gateway_index import Index
    from guavajam_test_support.storage_fixture import MemoryStore
    store=MemoryStore()
    for key,record in assets.items():
        store.upload(key.lstrip('/'),base64.b64decode(record['body']),record['mime'])
        pin_key(store,Index(store),key.lstrip('/'))
    private=directory/'private'
    manifest=build_preview(repo,sha,private,store=store)
    fixture={'root':str(output),'origin':ORIGIN,'assets':assets,'revision':sha,
             'preview_root':str(private),'preview_manifest':manifest,'code_payload':base64.b64encode(code_payload.encode()).decode()}
    (directory/'fixture.json').write_text(json.dumps(fixture))
    return fixture
