# Phonon-2 (offline, English) add-on for Subtitld

English subtitles from speech for [Subtitld](https://subtitld.org), offline,
on the CPU, with no PyTorch: [Phonon-2](https://huggingface.co/FermionResearch/Phonon-2)
from Fermion Research (weights CC BY 4.0, derived from NVIDIA's Parakeet TDT
0.6B v3) writes what is said, with punctuation and a time for each word.
Names and terms you list as hotwords are favoured.

It serves `asr.transcribe`, in English only; other languages are refused with
`unsupported_language`. Linux, macOS (Apple Silicon), Windows and Haiku.

## What it needs

- **Disk:** the model downloads from Hugging Face the first time it is
  needed, at a pinned revision, checked by sha256, into Subtitld's model
  cache: 1.18 GB. An interrupted download resumes. `HF_ENDPOINT` points it at
  a mirror; `PHONON2_PHONON_2_DIR` at a folder that already holds the file.
  Once it is in place, the add-on removes what version 0.0.1 downloaded
  (`speech/` and `models--FermionResearch--Phonon-2/` in the same folder).
- **Memory:** about 3.4 GB at its peak; the decoded sound adds about 4 MB a
  minute.
- **Time:** on an Intel Core i7-13700T (8 performance cores), the 12-minute
  film *Tears of Steel*, music and effects included: 57 seconds. Against the
  film's own English subtitles, 81% of their words came out, and 84% of the
  words written were theirs.

After the download nothing leaves the machine.

## Settings

| Setting | Default | |
|---|---|---|
| Hotwords | *(empty)* | names and terms to favour, separated by commas, up to 25; the audio still decides |
| One cue per sentence | on | off: a long sentence is cut at about two lines or 7 seconds |
| CPU threads | 0 | the performance cores on a CPU that has efficiency cores too, else one per core |

Each comes from the request's `options`, else from `PHONON2_<KEY>` as Subtitld
sets it from Configure.

## How it works

ffmpeg (Subtitld's own) reads the first audio track at 16 kHz mono.
[Silero VAD](https://github.com/snakers4/silero-vad) (MIT, in the archive)
finds the pauses, and the recording is cut into windows of 12 to 28 seconds
that end in one; Phonon-2 encodes each window whole. Every window goes to
Phonon-2, not only those where Silero heard speech: it misses dialogue under
music and effects. Subtitles close at the end of a sentence, at a pause of
1.5 seconds, or (with one cue per sentence off) at two lines or 7 seconds.
Each is sent to Subtitld as soon as it is finished. A cancel stops between two
windows.

The model runs in [audio.cpp](https://github.com/0xShug0/audio.cpp)
(Apache-2.0), a C++ runtime on ggml, which the add-on calls through its C API
with ctypes. `tools/build_native.py` builds audio.cpp 0.9.5 from source at a
pinned commit with only Phonon-2 and Silero VAD compiled in; on Haiku it first
applies `tools/patches/haiku/`. ggml picks the build for the processor it runs
on, from SSE4.2 to AVX-512. Phonon-2 runs as the audio.cpp project converted it
to GGUF (mixed 8-bit), larger than Fermion Research's 164 MB compressed file,
which only their own runtime reads. The add-on itself needs nothing but
Python's standard library.

## Building

Linux, in the AlmaLinux 8 container, so the archive runs on glibc 2.28 and
newer (needs Docker):

```bash
tools/build_linux.sh                      # audio.cpp, tests, the bundle, the archive
tools/test_archive.sh almalinux:8         # the archive, installed as Subtitld does, on AlmaLinux 8
```

Haiku, on Haiku, with HaikuPorts' Python 3.14 (no PyInstaller there: a shell
launcher runs the package):

```bash
python3.14 tools/build_native.py
python3.14 tools/build_haiku.py --out dist
```

From source:

```bash
python tools/build_native.py              # Linux: tools/build_native_linux.sh
pip install -e '.[build,dev]'
pytest                                    # the tests marked `weights` run once the model is in the cache
pyinstaller pyinstaller.spec --noconfirm
dist/phonon2-addon/phonon2-addon --self-test
```

The tests need ffmpeg on `PATH`. The release workflow builds, proves and
publishes Linux, macOS and Windows on a tag `v<version>` matching
`manifest.json`; a manual run can build only some platforms (`targets`). The
Haiku archive is built on Haiku and attached to the release.
`tools/assemble_licences.py` fails the build when a native file in the bundle
has no notice.

## Licence

The add-on is Apache-2.0. Phonon-2's weights are CC BY 4.0 (Fermion Research,
from NVIDIA's Parakeet TDT 0.6B v3, also CC BY 4.0; see
`THIRD_PARTY_LICENSES/models/`); Silero VAD is MIT. audio.cpp is Apache-2.0,
with ggml, cJSON, libyaml and llama.cpp's tokenizer (MIT) compiled in.
`THIRD_PARTY_LICENSES/` in each archive lists every file and its notice.
