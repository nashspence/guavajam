"""Record the external-file workflow against disposable real S3 and HTTPS services."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid

from workflow_session import command, digest, environment, environment_details, save, session, software

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = 'https://assets.publisher.test'
STATE = ['FIGURE', 'STAGING', 'ASSET_ORIGIN', 'IMAGE_LINK', 'PRIVATE_READ', 'DRAFT',
         'SIGNERS', 'RELEASE_ENV', 'REV', 'TIP']
CELLS = [
    ('setup', '''printf '%s' 'Original PNG path: ' >&2
IFS= read -r FIGURE
printf '%s' 'Staging credential file: ' >&2
IFS= read -r STAGING
printf '%s' 'Approved HTTPS asset origin: ' >&2
IFS= read -r ASSET_ORIGIN
python - "$ASSET_ORIGIN" <<'PY'
import json, sys
from pathlib import Path
policy = Path('content/asset-policy.json')
if policy.exists():
    assert json.loads(policy.read_text()) == {'origin': sys.argv[1]}, 'Existing origin differs; review before proceeding'
else:
    with policy.open('x') as f:
        f.write(json.dumps({'origin': sys.argv[1]}) + '\\n')
PY'''),
    ('prepare', '''guavajam prepare-asset "$FIGURE"
S3_ENV="$STAGING" guavajam assets upload "$FIGURE"'''),
    ('image-link', '''printf '%s' 'Reviewed image Markdown: ' >&2
IFS= read -r IMAGE_LINK
printf '\\n%s\\n' "$IMAGE_LINK" >> content/manuscript.md'''),
    ('qualify', '''printf '%s' 'Private read credential file: ' >&2
IFS= read -r PRIVATE_READ
git add content
guavajam validate-sources
git commit --no-gpg-sign -m 'Add reviewed image'
DRAFT=$(git rev-parse HEAD)
S3_ENV="$PRIVATE_READ" guavajam publication-prepare --revision "$DRAFT"'''),
    ('accept-example', '''git commit --amend -S -m 'Publish example image'
git switch guavajam
git merge --no-ff -S draft -m 'Accept example image'
git push origin guavajam
REV=$(git rev-parse HEAD)
REMOTE_LINE=$(git ls-remote origin refs/heads/guavajam)
TIP=$(printf '%s\\n' "$REMOTE_LINE" | cut -f1)
printf '%s\\n' "$REV" "$TIP"'''),
    ('release-example', '''printf '%s' 'External allowed-signers file: ' >&2
IFS= read -r SIGNERS
printf '%s' 'Separate release credential file: ' >&2
IFS= read -r RELEASE_ENV
S3_ENV="$PRIVATE_READ" guavajam assets-release --revision "$REV" \\
  --expected-tip "$TIP" --release-env "$RELEASE_ENV" \\
  --ssh-allowed-signers "$SIGNERS"'''),
    ('apply-example', '''S3_ENV="$PRIVATE_READ" guavajam assets-release --revision "$REV" \\
  --expected-tip "$TIP" --release-env "$RELEASE_ENV" \\
  --ssh-allowed-signers "$SIGNERS" --apply'''),
    ('delivery-check', 'guavajam verify-assets'),
]


def inside(output):
    from PIL import Image
    sys.path.insert(0, str(ROOT / 'tests/support'))
    from guavajam_test_support.discovery_fixture import Publisher
    from guavajam.asset_policy import public_response, response_chunks
    from guavajam.asset_storage import S3
    from guavajam.asset_release import Releases
    provenance = json.loads(Path('/qualification/source.json').read_text())
    case = {'steps': [], 'checks': []}
    receipt = {'schema': 'guavajam.workflow-exercise.v1', 'software': provenance['software'],
               'environment': {**environment(), 'storage': 'seaweedfs 4.53'},
               'details': {**environment_details(), 'provider': provenance['provider'],
                           'versioning': False, 'object_lock': False,
                           'fixture_sha256': digest(__file__)},
               'workflows': {'guide-assets.md': case}, 'passed': False}
    save(output / 'receipt.json', receipt)
    identities = json.loads(Path('/qualification/identities.json').read_text())['identities']
    common = {'S3_ENDPOINT': 'https://storage.publisher.test', 'S3_REGION': 'us-east-1',
              'S3_BUCKET': 'publication-assets', 'S3_VERSIONING': 'off',
              'S3_OBJECT_LOCK': 'off', 'S3_CONDITIONAL_WRITES': 'off'}
    roles = {item['name']: {**common, 'S3_ACCESS_KEY_ID': item['credentials'][0]['accessKey'],
                           'S3_SECRET_ACCESS_KEY': item['credentials'][0]['secretKey']}
             for item in identities}
    with tempfile.TemporaryDirectory(prefix='guavajam-assets-workflow-') as temporary:
        work = Path(temporary)
        p = Publisher(work / 'publisher')
        remote = work / 'publication.git'
        command('git', 'init', '--bare', '-q', str(remote))
        p.git('remote', 'add', 'origin', str(remote))
        p.git('push', '-q', 'origin', 'guavajam')
        p.git('switch', '-c', 'draft')
        figure = work / 'sample.png'
        Image.new('RGB', (17, 13), (40, 90, 120)).save(figure)
        raw = figure.read_bytes()
        key = 'sha256/' + hashlib.sha256(raw).hexdigest() + '.png'
        url = ORIGIN + '/' + key
        role_files = {}
        for name in ('publisher', 'delivery', 'release'):
            target = work / (name + '.env')
            target.write_text(''.join(key + '=' + value + '\n' for key, value in roles[name].items()))
            target.chmod(0o600)
            role_files[name] = target
        receipt['inputs'] = {'image_sha256': digest(figure), 'image_bytes': len(raw),
                             'image_shape': [17, 13], 'asset_origin': ORIGIN,
                             'asset_key': key, 'signer_policy_sha256': digest(p.allowed_signers),
                             'network_policy_sha256': digest('/qualification/network.json')}
        inputs = {'setup': '\n'.join([str(figure), str(role_files['publisher']), ORIGIN]) + '\n',
                  'image-link': '![Blue sample image](' + url + ')\n',
                  'qualify': str(role_files['delivery']) + '\n',
                  'release-example': str(p.allowed_signers) + '\n' + str(role_files['release']) + '\n'}
        states = {}
        def phase(name, cells):
            result = session(cells, output / name, cwd=p.repo, env={**p.env, **states},
                             inputs=inputs, state_names=STATE)
            case['steps'].extend(result['steps'])
            case['recorded_at'] = result['recorded_at']
            case['exit_code'] = result['exit_code']
            states.update(result['state'])
            save(output / 'receipt.json', receipt)
            if result['exit_code']:
                raise RuntimeError(f'asset workflow failed during {name}; see retained streams')
        phase('private', CELLS[:4])
        prepare_text = case['steps'][-1]['stdout']
        prepared = json.loads(prepare_text[prepare_text.index('{'):])
        assert prepared['revision'] == states['DRAFT']
        assert prepared['assets_verified'] is True and prepared['public_delivery_verified'] is False
        assert [asset['key'] for asset in prepared['assets']] == [key]
        assert url in case['steps'][1]['stdout']
        reader = S3(roles['delivery'], operation='inspect')
        assert Releases(reader).get(key) is None
        with public_response(url, 'image/png', method='HEAD') as response:
            assert response.status == 404
        case['checks'].append({'name': 'private preparation', 'passed': True,
                               'observation': 'The exact PNG was uploaded and privately verified. The committed draft names its SHA-256 key, release record is absent, and the HTTPS gateway returns 404.'})
        phase('plan', CELLS[4:6])
        plan = json.loads(case['steps'][-1]['stdout'])
        assert plan['revision'] == plan['publication_tip'] == states['REV'] == states['TIP']
        assert plan['assets'] == 1 and plan['applied'] is False and plan['public_delivery_verified'] is False
        assert Releases(reader).get(key) is None
        with public_response(url, 'image/png', method='HEAD') as response:
            assert response.status == 404
        case['checks'].append({'name': 'reviewed release plan', 'passed': True,
                               'observation': 'The signed local merge is the reviewed remote publication tip. Planning selects one asset, leaves release records absent, and the HTTPS gateway still returns 404.'})
        phase('delivery', CELLS[6:])
        applied = json.loads(case['steps'][-2]['stdout'])
        assert applied['applied'] is True and applied['public_delivery_verified'] is True
        assert applied['revision'] == states['REV']
        with public_response(url, 'image/png') as response:
            assert response.status == 200
            delivered = b''.join(response_chunks(response, len(raw)))
            assert delivered == raw
            assert response.getheader('X-GuavaJam-Asset-Publication') == states['REV']
        assert Releases(reader).get(key)['publication'] == states['REV']
        case['checks'].append({'name': 'released delivery', 'passed': True,
                               'observation': 'Explicit apply created the release for the accepted revision. Anonymous HTTPS GET returned the exact original PNG bytes and matching publication header; guavajam verify-assets exited 0.'})
        receipt['result'] = {'draft': states['DRAFT'], 'accepted_revision': states['REV'],
                             'reviewed_tip': states['TIP'], 'delivered_sha256': hashlib.sha256(delivered).hexdigest()}
        receipt['passed'] = True
        save(output / 'receipt.json', receipt)
    return receipt


def run(output):
    import yaml
    from guavajam.local_assets import initialize
    output.mkdir(parents=True, exist_ok=False)
    project = 'guavajam-workflow-' + uuid.uuid4().hex[:12]
    log = output / 'setup.jsonl'
    def execute(*args, check=True):
        result = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
        with log.open('a') as stream:
            stream.write(json.dumps({'command': list(args), 'exit_code': result.returncode,
                                    'stdout': result.stdout, 'stderr': result.stderr}) + '\n')
        if check and result.returncode:
            raise RuntimeError(f'asset setup command failed: {args[0]}; see {log}')
        return result
    host = {'software': software(ROOT), 'host': environment_details(),
            'docker': command('docker', 'version', '--format', '{{json .}}'),
            'compose': command('docker', 'compose', 'version')}
    save(output / 'host.json', host)
    installed = ROOT / 'some-implementations/a-guavajam-static-website-generator'
    with tempfile.TemporaryDirectory(prefix='guavajam-workflow-services-') as temporary:
        work = Path(temporary)
        work.chmod(0o755)
        private = initialize(work / 'private')
        for name in ('s3-identities.json', 'delivery-access-key', 'delivery-secret-key'):
            target = work / name
            target.write_bytes((private / name).read_bytes())
            target.chmod(0o644)
        cert = work / 'tls'
        cert.mkdir(mode=0o755)
        execute('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
                '-keyout', str(cert / 'key.pem'), '-out', str(cert / 'cert.pem'),
                '-days', '1', '-subj', '/CN=assets.publisher.test', '-addext',
                'subjectAltName=DNS:assets.publisher.test,DNS:storage.publisher.test')
        (cert / 'cert.pem').chmod(0o644)
        runner_image, gateway_image = project + '-runner', project + '-gateway'
        for image, target in ((runner_image, 'a-guavajam-static-website-generator'), (gateway_image, 'gateway')):
            execute('docker', 'build', '-t', image, '--target', target, '-f', str(installed / 'Dockerfile'), str(ROOT))
        base = yaml.safe_load((installed / 'compose.yaml').read_text())
        provider_image = base['services']['seaweedfs']['image']
        provenance = {'software': host['software'], 'provider': provider_image,
                      'runner_image': json.loads(command('docker', 'image', 'inspect', runner_image))[0]['Id'],
                      'gateway_image': json.loads(command('docker', 'image', 'inspect', gateway_image))[0]['Id']}
        save(work / 'source.json', provenance)
        save(output / 'source.json', provenance)
        records = output / 'container'
        records.mkdir(mode=0o777)
        records.chmod(0o777)  # Only public synthetic receipts; container UID is independently fixed at 1000.
        policy = work / 'network.json'
        policy.write_text('{}\n')
        policy.chmod(0o644)
        services = {
            'seaweedfs': {'image': provider_image, 'command': base['services']['seaweedfs']['command'],
                         'environment': {'S3_BUCKET': 'publication-assets'},
                         'volumes': ['objects:/data', str(work / 's3-identities.json') + ':/run/secrets/s3-identities.json:ro']},
            'assets': {'image': gateway_image, 'environment': {'ASSET_HOST': 'assets.publisher.test',
                       'S3_ENDPOINT': 'https://storage.publisher.test', 'S3_REGION': 'us-east-1',
                       'S3_BUCKET': 'publication-assets', 'S3_ADDRESSING_STYLE': 'path',
                       'S3_ACCESS_KEY_ID_FILE': '/run/secrets/delivery-access-key',
                       'S3_SECRET_ACCESS_KEY_FILE': '/run/secrets/delivery-secret-key',
                       'NODE_EXTRA_CA_CERTS': '/tls/cert.pem'},
                       'volumes': [str(work / name) + ':/run/secrets/' + name + ':ro' for name in ('delivery-access-key', 'delivery-secret-key')]
                                  + [str(cert) + ':/tls:ro']},
            'tls': {'image': 'nginx:stable-alpine@sha256:901e593c95dc85f5a729f5765516321366ef4ac401821431d408897e95287d0a',
                    'entrypoint': ['nginx'], 'command': ['-g', 'daemon off;'],
                    'volumes': [str(ROOT / 'tests/deployment/ingress.conf') + ':/etc/nginx/nginx.conf:ro', str(cert) + ':/tls:ro'],
                    'networks': {'default': {'aliases': ['assets.publisher.test', 'storage.publisher.test']}}},
            'runner': {'image': runner_image, 'entrypoint': ['python'], 'working_dir': '/tmp',
                       'read_only': True, 'tmpfs': ['/tmp'], 'cap_drop': ['ALL'],
                       'security_opt': ['no-new-privileges:true'],
                       'environment': {'SSL_CERT_FILE': '/tls/cert.pem',
                                       'GUAVAJAM_ASSET_NETWORK_POLICY': '/qualification/network.json'},
                       'volumes': [str(ROOT / 'tests') + ':/qualification/tests:ro',
                                   str(work / 's3-identities.json') + ':/qualification/identities.json:ro',
                                   str(work / 'source.json') + ':/qualification/source.json:ro',
                                   str(policy) + ':/qualification/network.json:ro',
                                   str(cert) + ':/tls:ro', str(records) + ':/record']},
        }
        config = work / 'compose.json'
        save(config, {'services': services, 'volumes': {'objects': {}}})
        compose = ['docker', 'compose', '-p', project, '-f', str(config)]
        try:
            execute(*compose, 'up', '-d', 'seaweedfs', 'assets', 'tls')
            subnet = command('docker', 'network', 'inspect', project + '_default', '--format', '{{(index .IPAM.Config 0).Subnet}}')
            save(policy, {'origin': ORIGIN, 'networks': [subnet]})
            deadline = time.monotonic() + 150
            while True:
                ready = execute(*compose, 'run', '--rm', '--no-deps', 'runner', '-c',
                                "import socket;socket.create_connection(('seaweedfs',8333),2).close();socket.create_connection(('tls',443),2).close();socket.create_connection(('assets',8080),2).close()", check=False)
                if ready.returncode == 0:
                    break
                if time.monotonic() >= deadline:
                    raise RuntimeError('local service readiness deadline exceeded')
                time.sleep(1)
            execute(*compose, 'run', '--rm', '--no-deps', 'runner',
                    '/qualification/tests/repository/workflow_assets.py', '--inside', '--output', '/record')
            receipt = json.loads((records / 'receipt.json').read_text())
            assert receipt['passed']
            receipt['passed'] = False
            receipt['environment']['host'] = host['host']['os']['ID'] + ' ' + host['host']['os']['VERSION_ID']
            receipt['host'] = host
            save(output / 'receipt.json', receipt)
        except Exception:
            execute(*compose, 'logs', '--no-color', '--tail', '80', check=False)
            raise
        finally:
            execute(*compose, 'down', '--volumes', '--remove-orphans')
            containers = command('docker', 'ps', '-aq', '--filter', 'label=com.docker.compose.project=' + project)
            volumes = command('docker', 'volume', 'ls', '-q', '--filter', 'label=com.docker.compose.project=' + project)
            save(output / 'cleanup.json', {'containers_removed': not containers, 'volumes_removed': not volumes})
            assert not containers and not volumes
    if software(ROOT) != host['software']:
        raise RuntimeError('software identity changed during the asset workflow')
    if command('git', 'status', '--porcelain', '--untracked-files=no', cwd=ROOT):
        raise RuntimeError('tracked software changed during the asset workflow')
    receipt['passed'] = True
    save(output / 'receipt.json', receipt)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--inside', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    result = inside(args.output.absolute()) if args.inside else run(args.output.absolute())
    print(json.dumps({'passed': result['passed'], 'receipt': str(args.output.absolute() / 'receipt.json')}))
