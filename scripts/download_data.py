#Download raw IE421 refugee project datasets. download_data scripti yani

import io
import os
import zipfile
import shutil
import hashlib
import json
import tempfile
from pathlib import Path
from datetime import datetime, timezone

import requests
import kagglehub


def project_root():
    override = os.environ.get("IE421_BASE")
    if override:
        return Path(override).expanduser().resolve()
    if "__file__" in globals():
        return Path(__file__).resolve().parent.parent
    for path in (Path.cwd(), *Path.cwd().parents):
        if (path / 'scripts' / 'download_data.py').is_file():
            return path
    raise RuntimeError('Open the project directory or set IE421_BASE.')


BASE = project_root()
RAW = BASE / 'data' / 'raw'
SOURCES = {
    'UNHCR': 'https://www.kaggle.com/datasets/unitednations/refugee-data',
    'Population': 'https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?downloadformat=csv',
    'GDP_PPP': 'https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.PP.KD?downloadformat=csv',
    'IDMC': 'https://www.internal-displacement.org/database/'
}


def download_unhcr(target):
    source_dir = Path(kagglehub.dataset_download('unitednations/refugee-data'))
    matches = list(source_dir.rglob('time_series.csv'))
    if len(matches) != 1:
        raise FileNotFoundError('Expected one time_series.csv in Kaggle dataset.')
    destination = target / 'time_series.csv'
    shutil.copyfile(matches[0], destination)
    return [destination]


def download_world_bank(indicator, target):
    url = f'https://api.worldbank.org/v2/country/all/indicator/{indicator}'
    response = requests.get(url, params={'downloadformat': 'csv', 'dataformat': 'table'}, timeout=120)
    response.raise_for_status()
    archive = io.BytesIO(response.content)
    if not zipfile.is_zipfile(archive):
        raise ValueError(f'{indicator}: World Bank did not return a ZIP file.')
    prefixes = [f'API_{indicator}', f'Metadata_Country_API_{indicator}', f'Metadata_Indicator_API_{indicator}']
    files = []
    with zipfile.ZipFile(archive) as z:
        for prefix in prefixes:
            matches = [name for name in z.namelist() if Path(name).name.startswith(prefix) and name.lower().endswith('.csv')]
            if len(matches) != 1:
                raise ValueError(f'{indicator}: Expected exactly one CSV for {prefix}; found {len(matches)}.')
            destination = target / Path(matches[0]).name
            with z.open(matches[0]) as source, destination.open('wb') as output:
                shutil.copyfileobj(source, output)
            files.append(destination)
    return files


def download_idmc(target):
    url = 'https://helix-tools-api.idmcdb.org/external-api/gidd/displacements/displacement-export/'
    response = requests.get(url, params={'client_id': 'IDMCWSHSOLO009', 'release_environment': 'RELEASE'}, timeout=180)
    response.raise_for_status()
    content = response.content
    if content.startswith(b'PK\x03\x04'):
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            if 'xl/workbook.xml' not in z.namelist() or z.testzip() is not None:
                raise ValueError('IDMC returned an invalid Excel workbook.')
    elif not content.startswith(b'\xd0\xcf\x11\xe0'):
        raise ValueError('IDMC API did not return a valid Excel file.')
    destination = target / 'idmc_displacement.xlsx'
    destination.write_bytes(content)
    return [destination]


def sha256_file(path):
    sha256 = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            sha256.update(chunk)
    return sha256.hexdigest()


def create_manifest(successful_sources, errors, files, status):
    manifest = {
        'downloaded_at_utc': datetime.now(timezone.utc).isoformat(),
        'status': status,
        'sources': SOURCES,
        'successful_sources': successful_sources,
        'errors': errors,
        'files': sorted(files, key=lambda item: item['filename'])
    }
    # Atomic replacement prevents readers from seeing a partially written JSON.
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=RAW, delete=False) as f:
        temporary = Path(f.name)
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    try:
        os.replace(temporary, RAW / 'download_manifest.json')
    finally:
        temporary.unlink(missing_ok=True)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    errors = {}
    successful_sources = []
    files = []
    tasks = [
        ('UNHCR', download_unhcr),
        ('Population', lambda target: download_world_bank('SP.POP.TOTL', target)),
        ('GDP_PPP', lambda target: download_world_bank('NY.GDP.PCAP.PP.KD', target)),
        ('IDMC', download_idmc)
    ]
    # Invalidate the previous manifest before attempting any download.
    create_manifest([], {}, [], 'in_progress')
    with tempfile.TemporaryDirectory(prefix='.download_', dir=RAW) as staging:
        staged = {}
        for name, function in tasks:
            print(f'\nDownloading {name}...')
            try:
                target = Path(staging) / name
                target.mkdir()
                paths = function(target)
                expected = 3 if name in ('Population', 'GDP_PPP') else 1
                if len(paths) != expected or any(not p.is_file() or p.stat().st_size == 0 for p in paths):
                    raise ValueError('Missing or empty downloaded files.')
                staged[name] = paths
                successful_sources.append(name)
                print(f'{name}: SUCCESS')
            except Exception as e:
                errors[name] = str(e)
                print(f'{name}: FAILED ({e})')
        # Publish only a complete batch; keep old files untouched on download failure.
        if not errors:
            try:
                for name, paths in staged.items():
                    for path in paths:
                        files.append({'filename': path.name, 'source': name, 'size_bytes': path.stat().st_size, 'sha256': sha256_file(path)})
                for paths in staged.values():
                    for path in paths:
                        os.replace(path, RAW / path.name)
                current_names = {item['filename'] for item in files}
                for indicator in ('SP.POP.TOTL', 'NY.GDP.PCAP.PP.KD'):
                    for prefix in (f'API_{indicator}', f'Metadata_Country_API_{indicator}', f'Metadata_Indicator_API_{indicator}'):
                        for old in RAW.glob(f'{prefix}*.csv'):
                            if old.name not in current_names and old.is_file():
                                old.unlink()
            except Exception as e:
                errors['publish'] = str(e)
                files = []
        create_manifest(successful_sources, errors, files, 'failed' if errors else 'complete')
    print('\n========== DOWNLOAD SUMMARY ==========')
    for name, _ in tasks:
        print(f"{name}: {'SUCCESS' if name in successful_sources else 'FAILED'}")
    print(f'\nSuccessful downloads: {len(successful_sources)}/{len(tasks)}')
    print('Manifest saved:', RAW / 'download_manifest.json')
    if errors:
        for name, error in errors.items():
            print(f'- {name}: {error}')
        raise SystemExit('Download batch failed. Do not run preprocessing.')


if __name__ == '__main__':
    main()
