"""Exercise the real HTTP services. No model replacements or fixtures for outputs."""
import argparse
import io
import json
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import wave

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:3000")
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--image2", type=Path)
    parser.add_argument("--out", default=".runtime/smoke", type=Path)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    def call(path, data=None, media=None):
        if isinstance(data, dict):
            data = json.dumps(data, ensure_ascii=False).encode()
            media = "application/json"
        req = Request(a.base + path, data=data, headers={"Content-Type": media} if media else {})
        start = time.perf_counter()
        try:
            resp = urlopen(req, timeout=120)
        except HTTPError as error:
            resp = error
        with resp:
            return resp.status, resp.headers, resp.read(), round((time.perf_counter() - start) * 1000)

    status, _, body, _ = call("/api/health")
    assert status == 200, (status, body)
    status, _, html, _ = call("/")
    assert status == 200 and b"<title>Imagem Clara" in html
    health = json.loads(body)
    report = {"health": health, "descriptions": [], "invalid": {}, "guidance": []}
    for img in [a.image, a.image] + ([a.image2] if a.image2 else []):
        kind = "image/png" if img.suffix.lower() == ".png" else "image/jpeg"
        status, _, body, elapsed = call("/api/describe", img.read_bytes(), kind)
        assert status == 200, (status, body)
        doc = json.loads(body)
        assert doc["original"] and doc["translated"] and (doc["original"].casefold() != doc["translated"].casefold()), doc
        report["descriptions"].append({"image": img.name, "httpMs": elapsed, **doc})
    report["differentPhotosDifferentCaptions"] = not a.image2 or report["descriptions"][0]["original"] != report["descriptions"][-1]["original"]
    assert report["differentPhotosDifferentCaptions"], report["descriptions"]

    status, headers, sound, elapsed = call("/api/speak", {"text": report["descriptions"][0]["translated"]})
    assert status == 200 and headers.get_content_type() == "audio/wav", (status, headers)
    assert headers.get("X-Audio-Language") == "pt-BR"
    with wave.open(io.BytesIO(sound)) as wav:
        seconds = wav.getnframes() / wav.getframerate()
        assert seconds > .15 and wav.getframerate() >= 16000
        report["audio"] = {"seconds": round(seconds, 2), "rateHz": wav.getframerate(), "bytes": len(sound),
                           "httpMs": elapsed, "synthesisMs": int(headers.get("X-TTS-MS", "0")),
                           "ttsPeakRssKiB": int(headers.get("X-TTS-RSS-KIB", "0"))}
    (a.out / "imagem-clara-exemplo-pt-br.wav").write_bytes(sound)

    revised = "Uma xícara branca e azul com café, sobre um pequeno prato."
    status, _, body, elapsed = call("/api/translate-to-english", {"text": revised})
    assert status == 200, (status, body)
    english_text = json.loads(body)["english"]
    assert all(token in english_text.casefold() for token in ["coffee", "cup", "small plate"]), english_text
    report["reverseTranslation"] = {"editedPortuguese": revised, "spokenEnglish": english_text, "httpMs": elapsed}
    status, headers, english, elapsed = call("/api/speak", {
        "text": english_text, "language": "en-US",
    })
    assert status == 200 and headers.get("X-Audio-Language") == "en-US", (status, headers)
    assert headers.get_content_type() == "audio/wav" and sound != english
    with wave.open(io.BytesIO(english)) as wav:
        seconds = wav.getnframes() / wav.getframerate()
        assert seconds > .15 and wav.getframerate() >= 16000
        report["englishAudio"] = {"seconds": round(seconds, 2), "rateHz": wav.getframerate(),
                                  "bytes": len(english), "httpMs": elapsed}
    (a.out / "imagem-clara-exemplo-en-us.wav").write_bytes(english)

    for context, question, expected in [("atividade", "incluir", "ATV-01"), ("decorativa", "incluir", "DEC-01"),
                                          ("atividade", "posicao", "ATV-02"), ("decorativa", "posicao", None)]:
        status, _, body, elapsed = call("/api/guidance", {"context": context, "question": question})
        assert status == 200
        item = json.loads(body)
        assert item["found"] is bool(expected) and item.get("id") == expected and item.get("source", {}).get("url")
        report["guidance"].append({"httpMs": elapsed, **item})
    for label, path, data, media, expected in [
        ("unsupported media", "/api/describe", b"zzz", "image/gif", 415),
        ("invalid image", "/api/describe", b"zzz", "image/jpeg", 400),
        ("invalid context", "/api/guidance", {"context": "xyz", "question": "incluir"}, None, 400),
        ("blank audio", "/api/speak", {"text": "  "}, None, 400),
        ("overlong audio", "/api/speak", {"text": "a" * 701}, None, 400),
        ("blank edited text", "/api/translate-to-english", {"text": " "}, None, 400),
        ("overlong edited text", "/api/translate-to-english", {"text": "a" * 701}, None, 400),
        ("unsupported audio language", "/api/speak", {"text": "Olá", "language": "fr-FR"}, None, 400),
        ("invalid audio language type", "/api/speak", {"text": "Olá", "language": {}}, None, 400),
        ("oversized upload", "/api/describe", bytes(8 * 1024 * 1024 + 1), "image/png", 413)
    ]:
        status, _, _, _ = call(path, data, media)
        assert status == expected, (label, status)
        report["invalid"][label] = status
    (a.out / "smoke.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
