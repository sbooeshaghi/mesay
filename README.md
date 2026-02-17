# mesay

`mesay` is a local voice-clone text-to-speech tool (CLI + Python library) built on MLX Qwen TTS.

It is designed for a simple workflow:
1. Create a profile.
2. Read a reference script and record your voice once.
3. Generate speech from new text with that profile.

## How It Works

`mesay` uses the Qwen base voice-clone model:
- Model: `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16`

Voice cloning here is prompt-conditioned:
- It uses `ref_audio` + matching `ref_text` as conditioning input.
- It does not create a permanently fine-tuned standalone voice checkpoint.

## Supported Languages

`Chinese, English, Japanese, Korean, German, French, Russian, Portuguese, Spanish, Italian`

`mesay train` writes one reference script per supported language in the profile.
Scripts are language-specific and similar in length.

## Requirements

- macOS with Apple Silicon recommended (for MLX performance)
- `uv` (for environment/package management)
- `uvx` available on PATH
- `ffmpeg` only needed when output format is not `.wav`

## Installation (uv + venv)

```bash
git clone https://github.com/sbooeshaghi/mesay.git
cd mesay
uv venv .venv
source .venv/bin/activate
uv pip install -e .
```

Optional profile storage location:

```bash
export MESAY_HOME=/absolute/path/to/mesay_data
```

If unset, default is `~/.mesay`.

## Quickstart

### 0) Install and activate (uv)

```bash
git clone https://github.com/sbooeshaghi/mesay.git
cd mesay
uv venv .venv
source .venv/bin/activate
uv pip install -e .
```

Quick check:

```bash
uv run mesay --help
```

### 1) Download/check model prerequisites

```bash
mesay install
```

This checks disk availability and downloads model files into local Hugging Face cache.

### 2) Initialize a profile

```bash
mesay train -p sina -l English
```

If `-p` is omitted, profile defaults to `default`:

```bash
mesay train
```

Then attach your recorded reference audio:

```bash
mesay train -p sina -l English -r "/path/to/ref_audio.m4a"
```

### 3) Generate speech

```bash
mesay -p sina -o output.wav "Your text here."
```

With language override:

```bash
mesay -p sina -l German -o output.wav "Your text here."
```

Save input text next to output audio:

```bash
mesay -p sina -o output.wav -s "Your text here."
```

Equivalent explicit command:

```bash
mesay say -p sina -o output.wav "Your text here."
```

## CLI Reference

### `mesay install`
- `--model` override model id
- `--min-free-gb` minimum free-space check threshold

### `mesay train`
- `-p, --profile` profile name (default `default`)
- `-l, --language` profile language
- `-r, --ref-audio` reference audio path
- `--skip-ref-text` keep existing reference scripts

### `mesay say`
- `-p, --profile` profile name
- `-o, --output` output audio path
- `-l, --language` per-call language override
- `--model` per-call model override
- `--chunk-max-chars` chunk size for long text
- `-s, --save-text` write `<output_basename>.txt` with input text

## What Is a Profile

A profile stores reusable voice-clone settings and references.

Default location:
- `~/.mesay/profiles/<profile>/profile.json`

If `MESAY_HOME` is set:
- `$MESAY_HOME/profiles/<profile>/profile.json`

Typical profile folder:

```text
profiles/
  sina/
    profile.json
    ref_audio.m4a
    ref_texts/
      english.txt
      spanish.txt
      german.txt
      ...
```

`profile.json` includes:
- model id
- default language
- active `ref_text_path`
- per-language `ref_text_paths`
- `ref_audio_path`

## Library Usage

```python
from pathlib import Path
from mesay.core import synthesize_text

synthesize_text(
    text="Hello world",
    profile="sina",
    output_path=Path("hello.wav"),
)
```

## Troubleshooting

- `No voice profile named 'default' was found. First run: mesay train -p default`
  - Run profile initialization first.
- Missing reference audio
  - Attach audio with `mesay train -p <profile> -r /path/to/audio.m4a`.
- Long text quality
  - Adjust `--chunk-max-chars` to control chunking behavior.
