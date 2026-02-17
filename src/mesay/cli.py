from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import (
    DEFAULT_LANG_CODE,
    DEFAULT_MODEL,
    DEFAULT_PROFILE_NAME,
    MesayError,
    SUPPORTED_LANGUAGES,
    install_models,
    load_profile,
    synthesize_text,
    train_profile,
)


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="mesay", description="Local voice-clone TTS")
    sub = ap.add_subparsers(dest="command")

    p_install = sub.add_parser("install", help="Check space and pre-download model files")
    p_install.add_argument("--model", default=DEFAULT_MODEL)
    p_install.add_argument("--min-free-gb", type=float, default=10.0)

    p_train = sub.add_parser("train", help="Create/update a voice profile")
    p_train.add_argument("-p", "--profile", default=DEFAULT_PROFILE_NAME)
    p_train.add_argument(
        "-l",
        "--language",
        default=DEFAULT_LANG_CODE,
        help=f"Language for this profile (supported: {', '.join(SUPPORTED_LANGUAGES)})",
    )
    p_train.add_argument("--lang-code", dest="language", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    p_train.add_argument("-r", "--ref-audio", default="", help="Path to recorded reference audio")
    p_train.add_argument(
        "--skip-ref-text",
        action="store_true",
        help="Do not rewrite the profile reference text file",
    )

    p_say = sub.add_parser("say", help="Generate speech from text")
    p_say.add_argument("text", nargs="+")
    p_say.add_argument("-p", "--profile", default=DEFAULT_PROFILE_NAME)
    p_say.add_argument("-o", "--output", default="mesay_output.wav")
    p_say.add_argument("--model", default="")
    p_say.add_argument(
        "-l",
        "--language",
        default="",
        help=f"Language override (supported: {', '.join(SUPPORTED_LANGUAGES)})",
    )
    p_say.add_argument("--lang-code", dest="language", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    p_say.add_argument("--chunk-max-chars", type=int, default=420)
    p_say.add_argument(
        "-s",
        "--save-text",
        action="store_true",
        help="Save input text next to output audio as a .txt file",
    )

    return ap


def _run_install(args: argparse.Namespace) -> int:
    result = install_models(model=args.model, min_free_gb=args.min_free_gb)
    est = result["estimated_size_bytes"]
    est_txt = "unknown" if est is None else f"{est / (1024**3):.2f} GB"
    free_txt = f"{result['free_space_bytes'] / (1024**3):.2f} GB"
    print(f"Model: {result['model']}")
    print(f"Estimated size: {est_txt}")
    print(f"Free space: {free_txt}")
    print(f"Downloaded to cache at: {result['local_path']}")
    return 0


def _run_train(args: argparse.Namespace) -> int:
    data = train_profile(
        profile=args.profile,
        ref_audio=(args.ref_audio or None),
        write_ref_text=not args.skip_ref_text,
        language=args.language,
    )
    profile = load_profile(args.profile)
    print(f"Profile ready: {args.profile}")
    print(f"Model: {profile.get('model', DEFAULT_MODEL)}")
    print(f"Language: {profile.get('lang_code', DEFAULT_LANG_CODE)}")
    print(f"Reference text: {profile.get('ref_text_path', '(missing)')}")
    print(f"Reference audio: {profile.get('ref_audio_path', '(missing)')}")
    ref_text_path = profile.get("ref_text_path", "")
    if ref_text_path:
        p = Path(ref_text_path)
        if p.exists():
            ref_text = p.read_text(encoding="utf-8").strip()
            if ref_text:
                print("")
                print("Reference text:")
                print("---")
                print(ref_text)
                print("---")
    if not args.ref_audio:
        print("")
        print("Next step:")
        print(f"1) Read the reference text at {profile.get('ref_text_path')}")
        print(f"2) Record audio, then run: mesay train -p {args.profile} -r /path/to/audio.m4a")
    if data.get("ref_audio_path"):
        print("")
        print("Ready for synthesis:")
        print(f'mesay -p {args.profile} -o output.wav "Your text here."')
    return 0


def _run_say(args: argparse.Namespace) -> int:
    text = " ".join(args.text).strip()
    out = synthesize_text(
        text=text,
        profile=args.profile,
        output_path=Path(args.output),
        model=(args.model or None),
        lang_code=(args.language or None),
        chunk_max_chars=args.chunk_max_chars,
    )
    print(f"Wrote audio: {out}")
    if args.save_text:
        txt_path = out.with_suffix(".txt")
        txt_path.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote text: {txt_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]

    known = {"install", "train", "say", "-h", "--help"}
    if argv and argv[0] not in known:
        argv = ["say", *argv]

    parser = _build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    try:
        if args.command == "install":
            return _run_install(args)
        if args.command == "train":
            return _run_train(args)
        if args.command == "say":
            return _run_say(args)
        raise MesayError(f"Unknown command: {args.command}")
    except MesayError as e:
        print(f"mesay error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
