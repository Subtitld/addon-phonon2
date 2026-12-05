"""asr.transcribe through the request handler and the frame loop, with stand-in models.

Copyright 2026 Subtitld contributors
SPDX-License-Identifier: Apache-2.0
"""

from __future__ import annotations

import io
import json

from conftest import JFK, make_media, needs_ffmpeg
from phonon2_addon import __main__ as addon
from phonon2_addon import ADDON_ID, engine, spec


def _terminal(frames):
    final = [f for f in frames if f['type'] in ('result', 'error')]
    assert len(final) == 1, frames
    return final[0]


def test_missing_audio_is_refused(run, tmp_path):
    assert _terminal(run('asr.transcribe', {}))['code'] == 'bad_params'
    assert _terminal(run('asr.transcribe', {'audio_path': str(tmp_path / 'nope.wav')}))['code'] == 'bad_params'


def test_languages_other_than_english_are_refused(run, fake):
    final = _terminal(run('asr.transcribe', {'audio_path': str(JFK), 'language': 'pt-BR'}))
    assert final['code'] == 'unsupported_language' and 'English' in final['message']
    assert fake.loads == []


@needs_ffmpeg
def test_transcribes_with_timed_words(run, fake):
    frames = run('asr.transcribe', {'audio_path': str(JFK), 'language': 'en-US', 'options': {}})
    final = _terminal(frames)
    assert final['type'] == 'result', final
    data = final['data']
    assert data['language'] == 'en' and data['model'] == spec.PHONON2.key
    assert abs(data['duration_sec'] - 11.0) < 0.05
    segments = data['segments']
    assert [s['text'] for s in segments][:2] == ['Hello there.', 'How are you?']
    for segment in segments:
        assert segment['words'] and segment['words'][0]['start'] == segment['start']
        assert segment['words'][-1]['end'] == segment['end']
    assert [s['start'] for s in segments] == sorted(s['start'] for s in segments)
    partials = [f['data']['segment'] for f in frames if f['type'] == 'partial']
    assert partials == segments
    values = [f['value'] for f in frames if f['type'] == 'progress']
    assert values == sorted(values) and values[-1] == 1.0
    assert fake.loads == ['Phonon-2', 'Silero VAD']


@needs_ffmpeg
def test_no_language_means_english(run, fake):
    final = _terminal(run('asr.transcribe', {'audio_path': str(JFK), 'language': 'auto'}))
    assert final['type'] == 'result' and final['data']['language'] == 'en'


@needs_ffmpeg
def test_hotwords_reach_the_model(run, fake):
    final = _terminal(run('asr.transcribe', {'audio_path': str(JFK), 'language': 'en',
                                             'options': {'hotwords': 'Ada Lovelace, CUDA,\nAda Lovelace'}}))
    assert final['type'] == 'result'
    assert fake.hotwords and all(h == ['Ada Lovelace', 'CUDA'] for h in fake.hotwords)


@needs_ffmpeg
def test_a_long_recording_goes_through_in_windows(run, fake, tmp_path):
    media = make_media(tmp_path / 'clip.mkv', 60.0)
    final = _terminal(run('asr.transcribe', {'audio_path': str(media), 'language': 'en'}))
    assert final['type'] == 'result'
    assert len(fake.windows) == 3
    assert max(fake.windows) <= spec.WINDOW_MAX_SEC * spec.RATE
    assert abs(sum(fake.windows) - 60.0 * spec.RATE) < spec.RATE * 0.1
    starts = [s['start'] for s in final['data']['segments']]
    assert starts == sorted(starts) and starts[-1] > 40.0


@needs_ffmpeg
def test_the_model_is_loaded_once(run, fake):
    for _ in range(2):
        assert _terminal(run('asr.transcribe', {'audio_path': str(JFK), 'language': 'en'}))['type'] == 'result'
    assert fake.loads == ['Phonon-2', 'Silero VAD'] and fake.closed == []


@needs_ffmpeg
def test_new_threads_reload_the_models(run, fake):
    for threads in (2, 2, 4):
        assert _terminal(run('asr.transcribe', {'audio_path': str(JFK), 'language': 'en',
                                                'options': {'threads': threads}}))['type'] == 'result'
    assert fake.loads.count('Phonon-2') == 2 and fake.closed == ['Silero VAD', 'Phonon-2']


@needs_ffmpeg
def test_a_cancel_between_windows(run, fake, tmp_path):
    media = make_media(tmp_path / 'clip.mkv', 60.0)
    state = addon._Request('req-1')
    fake.on_window = lambda count: state.cancel.set() if count == 1 else None
    final = _terminal(run('asr.transcribe', {'audio_path': str(media), 'language': 'en'}, state))
    assert final['code'] == 'cancelled' and len(fake.windows) == 1


@needs_ffmpeg
def test_a_failing_model_is_one_error(run, fake, monkeypatch):
    def broken(*args):
        raise engine.EngineError('boom')
    monkeypatch.setattr(engine, 'transcribe', broken)
    final = _terminal(run('asr.transcribe', {'audio_path': str(JFK), 'language': 'en'}))
    assert final['code'] == 'internal' and 'boom' in final['message']


@needs_ffmpeg
def test_a_download_failure_is_retryable(run, fake, monkeypatch):
    monkeypatch.setattr(engine, 'weights_present', lambda weights: False)
    monkeypatch.setattr(engine, 'missing_bytes', lambda weights: weights.bytes)

    def offline(weights, progress, cancel):
        raise engine.DownloadError('no network')
    monkeypatch.setattr(engine, 'ensure_weights', offline)
    final = _terminal(run('asr.transcribe', {'audio_path': str(JFK), 'language': 'en'}))
    assert final['code'] == 'network_unavailable' and final['retryable'] is True


def test_options_come_from_the_request_or_the_environment(monkeypatch):
    for key in ('THREADS', 'HOTWORDS', 'SLICE_BY_PHRASES'):
        monkeypatch.delenv(f'{spec.ENV_PREFIX}_{key}', raising=False)
    assert addon._threads({}) == 0
    assert addon._threads({'threads': '6'}) == 6
    assert addon._threads({'threads': 1000}) == 256
    assert addon._threads({'threads': 'many'}) == 0
    monkeypatch.setenv(f'{spec.ENV_PREFIX}_THREADS', '5')
    assert addon._threads({}) == 5
    monkeypatch.setenv(f'{spec.ENV_PREFIX}_HOTWORDS', 'Subtitld, Haiku')
    monkeypatch.setenv(f'{spec.ENV_PREFIX}_SLICE_BY_PHRASES', 'false')
    options = addon._options({})
    assert options['hotwords'] == ['Subtitld', 'Haiku'] and options['slice_by_phrases'] is False
    assert addon._options({'hotwords': ['a', ' b ', '']})['hotwords'] == ['a', 'b']


def test_at_most_25_hotwords():
    many = ', '.join(f'word{i}' for i in range(40))
    assert addon._hotwords({'hotwords': many}) == [f'word{i}' for i in range(spec.MAX_HOTWORDS)]


def test_language_codes():
    assert addon._language_code('en-GB') == 'en'
    assert addon._language_code('auto') == addon._language_code('') == ''


def test_the_frame_loop_answers_every_request(monkeypatch):
    frames: list[dict] = []
    monkeypatch.setattr(addon, '_emit', frames.append)
    started = []
    monkeypatch.setattr(addon, '_spawn', lambda req_id, target, params: started.append((req_id, target, params)))
    lines = [{'type': 'ready', 'host': 'test'},
             {'id': 'a', 'type': 'asr.transcribe', 'params': {'audio_path': 'x'}},
             {'id': 'b', 'type': 'asr.align', 'params': {'audio_path': 'y'}},
             {'id': 'c', 'type': 'asr.transcribe', 'params': []},
             {'id': 'd', 'type': 'tts.synthesize', 'params': {}},
             {'type': 'cancel', 'target': 'zzz'},
             {'type': 'shutdown'}]
    stream = io.BytesIO(b'not json\n' + b''.join(json.dumps(line).encode() + b'\n' for line in lines))
    monkeypatch.setattr(addon, '_PROTO_IN', stream)
    assert addon._main_loop() == 0
    assert started == [('a', addon._handle_transcribe, {'audio_path': 'x'})]
    assert [(f['id'], f['code']) for f in frames] == [('b', 'bad_params'), ('c', 'bad_params'), ('d', 'bad_params')]


def test_hello_names_the_task(monkeypatch):
    frames: list[dict] = []
    monkeypatch.setattr(addon, '_emit', frames.append)
    addon._send_hello()
    hello = frames[0]
    assert hello['addon'] == ADDON_ID and hello['version'] == addon.ADDON_VERSION
    assert [c['task'] for c in hello['capabilities']] == ['asr.transcribe']
    assert hello['capabilities'][0]['languages'] == ['en']
