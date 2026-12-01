# The models

One model is in this archive; the other is downloaded the first time it is
needed, from Hugging Face at the revision `phonon2_addon/spec.py` pins, and
checked against its sha256.

| Model | Licence | Where it comes from | When it downloads |
|-------|---------|---------------------|-------------------|
| Silero VAD (`silero_vad_16k.safetensors`, 1.2 MB): finds the pauses between which the sound is cut | MIT, by the Silero Team ([Silero-VAD-MIT.txt](Silero-VAD-MIT.txt)) | [snakers4/silero-vad](https://github.com/snakers4/silero-vad), as audio.cpp 0.9.5 prepares and ships it | In this archive |
| Phonon-2 (`Phonon-2-GGUF/phonon-2-mixed-q8.gguf`, 1.18 GB): writes what is said, in English, with a time for each word | CC BY 4.0, by Fermion Research, derived from NVIDIA's Parakeet TDT 0.6B v3 (CC BY 4.0) ([CC-BY-4.0.txt](CC-BY-4.0.txt), [Phonon-2-NOTICE.txt](Phonon-2-NOTICE.txt)) | [FermionResearch/Phonon-2](https://huggingface.co/FermionResearch/Phonon-2), converted to GGUF (mixed 8-bit) by the audio.cpp project in [audio-cpp/audio.cpp-gguf](https://huggingface.co/audio-cpp/audio.cpp-gguf) | The first transcription |

Phonon-2: Copyright 2026 Fermion Research. Its encoder's linear weights were
re-trained and quantised by Fermion Research from NVIDIA's Parakeet TDT 0.6B
v3 (Copyright NVIDIA Corporation); both are licensed under the Creative
Commons Attribution 4.0 International licence. The audio.cpp project
converted Fermion Research's files to GGUF, storing some matrices in 8 bits;
Subtitld runs that file on your computer and changes nothing in it.
Phonon-2-NOTICE.txt is Fermion Research's notice as it ships with the GGUF,
including the training data it names.
