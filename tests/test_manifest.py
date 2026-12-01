"""manifest.json agrees with the code: identity, version, settings, models.

Copyright 2026 Subtitld contributors
SPDX-License-Identifier: Apache-2.0
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from phonon2_addon import ADDON_ID, __version__, engine, spec
from phonon2_addon import __main__ as addon

REPO = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((REPO / 'manifest.json').read_text(encoding='utf-8'))
FIELDS = {field['key']: field for field in MANIFEST['config_schema']['fields']}


def test_identity_and_version():
    assert MANIFEST['id'] == ADDON_ID
    assert MANIFEST['executable'] == f'bin/{ADDON_ID}-addon'
    assert MANIFEST['tasks'] == ['asr.transcribe']
    assert MANIFEST['languages'] == list(spec.LANGUAGES)
    assert MANIFEST['platforms'] == ['linux', 'macos', 'windows', 'haiku']
    pyproject = (REPO / 'pyproject.toml').read_text(encoding='utf-8')
    assert re.search(r'^version = "([^"]+)"', pyproject, re.M).group(1) == __version__
    assert MANIFEST['version'] == __version__ == addon.ADDON_VERSION
    assert re.fullmatch(r'\d\d\.\d{1,2}\.\d+', __version__)


def test_the_settings_are_the_ones_the_code_reads():
    assert set(FIELDS) == {'hotwords', 'slice_by_phrases', 'threads'}
    assert FIELDS['hotwords']['default'] == '' and addon._options({})['hotwords'] == []
    assert FIELDS['slice_by_phrases']['default'] is True
    field = FIELDS['threads']
    assert field['type'] == 'int' and field['min'] == 0 and field['default'] == 0 and field['max'] == 256


def test_the_model_entries_match_the_spec():
    models = {m['id']: m for m in MANIFEST['models']}
    entry = models[spec.PHONON2.key]
    assert entry['repo'] == spec.PHONON2.repo and entry['revision'] == spec.PHONON2.revision
    assert entry['size_mb'] == round(spec.PHONON2.bytes / 1e6) and entry['bundled'] is False
    assert entry['license'] == 'CC-BY-4.0'
    assert models['silero-vad']['bundled'] is True
    assert MANIFEST['compute'] == 'cpu'
    assert MANIFEST['ram_required_mb'] >= spec.RAM_GB * 900


def test_the_licence_files_are_committed():
    folder = REPO / 'THIRD_PARTY_LICENSES' / 'models'
    for name in (spec.PHONON2.licence, 'README.md', 'Silero-VAD-MIT.txt', 'Phonon-2-NOTICE.txt'):
        assert (folder / name).is_file()


def test_the_spec_is_consistent():
    assert spec.WINDOW_MIN_SEC < spec.WINDOW_MAX_SEC <= 30.0
    assert re.fullmatch(r'[0-9a-f]{64}', spec.BUNDLED_SHA256)
    for _name, size, sha in spec.PHONON2.files:
        assert size > 0 and re.fullmatch(r'[0-9a-f]{64}', sha)
    options = dict(spec.PHONON2.session_options)
    assert all(key.startswith(spec.ASR_FAMILY + '.') for key in options)


def test_cpu_lists_parse():
    assert engine._cpu_list('0-3,8,10-11\n') == [0, 1, 2, 3, 8, 10, 11]
