from io import BytesIO
from pathlib import Path
from threading import Lock
from time import perf_counter
import os
import resource
import sys
import wave

from flask import Flask, Response, jsonify, request
from piper_tts import PiperVoice

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8192
model_dir = Path(os.environ.get("MODEL_DIR", ".runtime/models"))
voice_files = {
    "pt-BR": model_dir / "voice/pt_BR-faber-medium.onnx",
    "en-US": model_dir / "voice/en_US-lessac-medium.onnx",
}
_lock = Lock()
_voices = {}


def config_for(model):
    return model.with_suffix(".onnx.json")


@app.get("/health")
def health():
    ready = [language for language, model in voice_files.items()
             if model.is_file() and config_for(model).is_file()]
    present = len(ready) == len(voice_files)
    return jsonify(ok=present, engine="Piper", languages=ready), 200 if present else 503


@app.post("/speak")
def speak():
    body = request.get_json(silent=True)
    text = body.get("text") if isinstance(body, dict) else None
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 700:
        return jsonify(error="Informe um texto entre 1 e 700 caracteres."), 400
    language = body.get("language", "pt-BR")
    if not isinstance(language, str) or language not in voice_files:
        return jsonify(error="Escolha português (Brasil) ou inglês (EUA)."), 400
    if not _lock.acquire(blocking=False):
        return jsonify(error="A voz está processando outro pedido."), 429
    try:
        started = perf_counter()
        if language not in _voices:
            model = voice_files[language]
            _voices[language] = PiperVoice.load(str(model), config_path=str(config_for(model)), use_cuda=False)
        result = BytesIO()
        with wave.open(result, "wb") as wav:
            _voices[language].synthesize_wav(text.strip(), wav)
        return Response(result.getvalue(), mimetype="audio/wav", headers={
            "X-TTS-MS": str(round((perf_counter() - started) * 1000)),
            "X-TTS-RSS-KIB": str(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // (1024 if sys.platform == "darwin" else 1)),
            "X-Audio-Language": language,
            "Cache-Control": "no-store",
        })
    except Exception:
        app.logger.exception("Local speech synthesis failed")
        return jsonify(error="Não foi possível gerar o áudio com a voz local."), 503
    finally:
        _lock.release()
