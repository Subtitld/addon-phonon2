"""What this add-on runs: Fermion Research's Phonon-2, through audio.cpp.

Copyright 2026 Subtitld contributors
SPDX-License-Identifier: Apache-2.0
"""

from __future__ import annotations

from dataclasses import dataclass

ENV_PREFIX = 'PHONON2'               # options arrive as PHONON2_<KEY>

# audio.cpp: its targets in CMakeLists (AUDIOCPP_MODELS). Silero VAD is always
# compiled in.
CMAKE_MODEL = 'phonon2_asr'
ASR_FAMILY = 'phonon2_asr'
VAD_FAMILY = 'silero_vad'

RATE = 16000

# Silero VAD's weights travel in the archive (tools/build_native.py copies them
# from the audio.cpp tree): (folder under assets/, file).
BUNDLED_WEIGHTS = ('framework/models/silero_vad', 'silero_vad_16k.safetensors')
BUNDLED_SHA256 = 'c59271c284ae9c8335d795d60e0bfdb71aaaceec578d9bd9ffc1b8153c319ea1'


@dataclass(frozen=True)
class Weights:
    """A model's files: downloaded on first use into the host's model cache,
    from `repo` at a pinned revision, each checked by sha256."""
    key: str
    name: str                        # for messages
    repo: str
    revision: str
    dirname: str                     # its folder in the model cache
    files: tuple                     # (path in the repository, bytes, sha256)
    load: str                        # what audio.cpp loads, in that folder: a file, or '' for the folder
    licence: str                     # in THIRD_PARTY_LICENSES/models/
    session_options: tuple = ()      # (key, value) for its audio.cpp session

    @property
    def bytes(self) -> int:
        return sum(size for _name, size, _sha in self.files)


GGUF_REPO = 'audio-cpp/audio.cpp-gguf'
GGUF_REVISION = '260c7cdefe0c7508190235869deae079782dd5e4'

# audio.cpp's conversion of Fermion Research's compressed checkpoint: larger
# on disk than the 164 MB original, which only fermion's own runtime reads.
# Its matrices stay as the file stores them, as audio.cpp advises: in 8 bits
# they took 1 GB less memory but 40% longer on Tears of Steel, with the same
# words recalled. The arenas are sized for this model; their defaults (3 GB of
# weights, 1 GB of encoder graph) would be reserved as they are on Haiku,
# which doesn't overcommit.
PHONON2 = Weights(
    key='phonon-2', name='Phonon-2', repo=GGUF_REPO, revision=GGUF_REVISION,
    dirname='Phonon-2-GGUF',
    files=(('Phonon-2-GGUF/phonon-2-mixed-q8.gguf', 1183640960,
            '8245772967def6edbb7ac54d2c453ecc13040687a5709c83d4200af339b51ff2'),),
    load='phonon-2-mixed-q8.gguf', licence='CC-BY-4.0.txt',
    session_options=(('phonon2_asr.weight_context_mb', '1536'),
                     ('phonon2_asr.encoder_graph_arena_mb', '512'),
                     ('phonon2_asr.decoder_graph_arena_mb', '64')))

LANGUAGES = ('en',)
# Phonon-2 favours at most this many hotwords per call.
MAX_HOTWORDS = 25

# The recording goes through the model in windows of WINDOW_MIN_SEC to
# WINDOW_MAX_SEC, cut where Silero VAD hears a pause (timing.windows): progress,
# a cancel between two, and memory that stays the same for a two-hour film.
# Phonon-2 encodes up to 30 s in one pass (full context).
WINDOW_MAX_SEC = 28.0
WINDOW_MIN_SEC = 12.0
MIN_SILENCE_MS = 300
SPEECH_PAD_MS = 100

# Memory, for the messages: 3.4 GB at its peak on a 28 s window.
RAM_GB = 3.5
