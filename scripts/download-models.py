"""Download only the pinned CPU assets; no paid inference, login, or tokens."""
import argparse
import concurrent.futures
from pathlib import Path
import subprocess

CAPTION = "Xenova/vit-gpt2-image-captioning"
TRANSLATION = "Xenova/opus-mt-en-ROMANCE"
TRANSLATION_EN = "Xenova/opus-mt-ROMANCE-en"
REVISIONS = {
    CAPTION: "077550ae0729f9af280c9d885ea9b0380fc8e815",
    TRANSLATION: "9d2ba69ac80c8e8453c3d9a1e2323a0e7b8ca3cd",
    TRANSLATION_EN: "f60feaabe8bb435a5871e7702b25f53a01e770f8",
    "rhasspy/piper-voices": "614fc090ceb399b07c52e6c9e4c8cc6523a44b9f",
}
COMMON = ["config.json", "generation_config.json", "tokenizer.json", "tokenizer_config.json",
          "special_tokens_map.json", "onnx/encoder_model_quantized.onnx",
          "onnx/decoder_model_merged_quantized.onnx"]
VOICES = (
    ("pt/pt_BR/faber/medium", "pt_BR-faber-medium.onnx", "MODEL_CARD"),
    ("en/en_US/lessac/medium", "en_US-lessac-medium.onnx", "en_US-lessac-medium.MODEL_CARD"),
)

def fetch(job):
    repo, remote, local = job
    local.parent.mkdir(parents=True, exist_ok=True)
    threshold = 1_000_000 if remote.endswith(".onnx") else 10
    if local.is_file() and local.stat().st_size >= threshold:
        print(f"Cached: {local}", flush=True)
        return
    tmp = local.with_suffix(local.suffix + ".download")
    url = f"https://huggingface.co/{repo}/resolve/{REVISIONS[repo]}/{remote}?download=true"
    subprocess.run(["curl", "-fLsS", "--retry", "3", "--connect-timeout", "15",
                    "--max-time", "240", "-o", str(tmp), url], check=True)
    if tmp.stat().st_size < threshold:
        raise ValueError(f"Asset unexpectedly small: {remote}")
    tmp.replace(local)
    print(f"{local.stat().st_size:>11}  {remote}", flush=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", default=".runtime/models")
    p.add_argument("--group", choices=("all", "vision-text", "voice"), default="all")
    args = p.parse_args()
    root = Path(args.output)
    jobs = []
    if args.group in ("all", "vision-text"):
        for repo, files in [(CAPTION, COMMON + ["preprocessor_config.json", "vocab.json"]),
                            (TRANSLATION, COMMON + ["source.spm", "target.spm", "vocab.json"]),
                            (TRANSLATION_EN, COMMON + ["source.spm", "target.spm", "vocab.json"])]:
            jobs.extend((repo, f, root / repo / f) for f in files)
    if args.group in ("all", "voice"):
        for directory, model, card in VOICES:
            for remote, local in ((model, model), (model + ".json", model + ".json"), ("MODEL_CARD", card)):
                jobs.append(("rhasspy/piper-voices", f"{directory}/{remote}", root / "voice" / local))
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        list(executor.map(fetch, jobs))

if __name__ == "__main__":
    main()
