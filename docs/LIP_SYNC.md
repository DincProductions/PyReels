See [PyReels 1.3](PYREELS_1_3_TR.md) for the integrated Studio / CLI voice workflow.

# Automatic Lip Sync (`pyreels/lipsync.py`)

100% local WAV / MP3 / OGG lip sync supporting **13 canonical visemes**: `SIL`, `AA`, `EE`, `IH`, `OH`, `OU`, `MBP`, `FV`, `L`, `SZ`, `TD`, `KG`, `WQ`. Works directly with ElevenLabs MP3/WAV exports.

## Modes
1. **`spectral_formant` (default):** Local FFT formant/fricative/ZCR/flux acoustic classifier + coarticulation smoothing.
2. **`text_aligned` (`--transcript "..."`):** Transcript-assisted grapheme-to-viseme alignment on active speech segments.
3. **`amplitude_fallback` (`--fallback`):** Explicitly labeled low-accuracy (`low_amplitude_fallback`) volume-only fallback.

## CLI Usage
```bash
pyreels lipsync generate dialogue.wav --transcript "Is anyone there? Stay back!" -o dialogue_lipsync.json --json
pyreels lipsync inspect dialogue_lipsync.json --json
```
