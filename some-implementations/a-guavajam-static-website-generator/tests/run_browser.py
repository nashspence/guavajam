"""Qualify actual rendered files; browser scripts never replace their CSP."""
from pathlib import Path
import argparse,json,os,subprocess,sys,tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tests/support'))
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).parent)]
from browser_fixture import make_fixture


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--prepare',type=Path);parser.add_argument('--output',type=Path);args=parser.parse_args()
    # The complete private preview journey exercises real scoped search.
    # Match the search harnesses and fail during preparation if npm assets are absent.
    os.environ.setdefault('GUAVAJAM_SQLITE_WASM_DIR', str(
        Path(__file__).resolve().parents[3] / 'node_modules/@sqlite.org/sqlite-wasm/dist'))
    os.environ['GUAVAJAM_REQUIRE_SEARCH'] = '1'
    if args.prepare:
        fixture=make_fixture(args.prepare);print('Prepared browser fixture revision:',fixture['revision']);return 0
    with tempfile.TemporaryDirectory(prefix='guavajam-browser-') as directory:
        root=Path(directory);fixture=make_fixture(root/'fixture');output=args.output or root/'evidence'
        result=subprocess.run(['node',str(Path(__file__).with_name('test_browser.mjs')),str(root/'fixture/fixture.json'),str(output)],check=False)
        if result.returncode==0:
            from verify_print import verify
            verify(output,fixture)
            result=subprocess.run(['node',str(Path(__file__).with_name('test_preview_browser.mjs')),str(root/'fixture/fixture.json')],check=False)
        return result.returncode
if __name__=='__main__':sys.exit(main())
