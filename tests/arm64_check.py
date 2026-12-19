"""Verify a running Garden Tile OCI stack from the repository root."""
import json
import subprocess
import sys


def compose(*args):
    return subprocess.check_output(['docker', 'compose', *args], text=True, timeout=600 if "--emulated" in sys.argv else 150).strip()


def main():
    config = json.loads(compose('config', '--format', 'json'))
    if config['name'] not in {'garden-tile-oci', 'garden-tile-oci-production'}:
        raise SystemExit('Use the isolated Garden Tile OCI project.')
    services = list(config['services'])
    ids = compose('ps', '-q').splitlines()
    if not ids:
        raise SystemExit('Start the OCI services first.')
    rows = subprocess.check_output([
        'docker', 'inspect', '--format',
        '{{index .Config.Labels "com.docker.compose.service"}} {{.Image}} {{.State.Status}}', *ids
    ], text=True)
    by_service = {name: (image, state) for name, image, state in
                  (row.split() for row in rows.splitlines())}
    for name in services:
        if name not in by_service or by_service[name][1] != 'running':
            raise SystemExit(f'{name} is not running')
    def run(service, *args):
        return compose('exec', '-T', service, *args)

    # Image tags can point to a multi-platform index. Check the running
    # environment so containerd and classic Docker image stores both work.
    for name in services:
        arch = run(name, 'uname', '-m')
        print(name, arch, flush=True)
        if (name == 'redis' and '--emulated' in sys.argv and arch == 'x86_64'
                and config['name'] == 'garden-tile-oci'):
            print('Redis on x86 for local emulation only')
            continue
        if arch not in ('aarch64', 'arm64'):
            raise SystemExit(f'Unexpected architecture for {name}')

    result = run('postgres', 'psql', '-U', 'postgres', '-d', 'garden', '-At',
                 '-v', 'ON_ERROR_STOP=1', '-c',
                 "SELECT postgis_lib_version(), ST_DWithin('POINT(73.85 18.52)'::geography,"
                 "'POINT(73.85 18.53)'::geography, 2000);")
    if not result.endswith('|t'):
        raise SystemExit('Unexpected PostGIS distance result')
    print('PostGIS version and proximity check', result)
    if '--quick' not in sys.argv:
        for name in ('core', 'location', 'plant-doctor', 'recommendations'):
            print(name, run(name, 'python', '-m', 'pip', 'check'))
        print(run('location', 'python', '-c',
                  'from django.contrib.gis.gdal import GDAL_VERSION; print("GDAL", GDAL_VERSION)'))
    if config['name'] == 'garden-tile-oci':
        port = config['services']['gateway']['ports'][0]['published']
        subprocess.run([sys.executable, 'tests/smoke.py', f'http://127.0.0.1:{port}'], check=True)


if __name__ == '__main__':
    main()
