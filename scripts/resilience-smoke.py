"""Validate isolation of search, vision and audio failure states; models are real."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import argparse
import contextlib
import json
import os
import socket
import subprocess
import tempfile
from threading import Barrier
import time

parser = argparse.ArgumentParser()
parser.add_argument("--chromium")
parser.add_argument("--out", default=".runtime/resilience", type=Path)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
model_dir = str(Path(os.environ.get("MODEL_DIR", ".runtime/models")).resolve())
photo = Path("examples/cafe.png").read_bytes()

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

def call(base, path, data=None, media=None):
    if isinstance(data, dict):
        data = json.dumps(data).encode()
        media = "application/json"
    q = Request(base + path, data=data, headers={"Content-Type": media} if media else {})
    try:
        response = urlopen(q, timeout=120)
    except HTTPError as e:
        response = e
    with response:
        return response.status, response.read()

@contextlib.contextmanager
def start(name, models):
    port, no_tts = free_port(), free_port()
    while no_tts == port:
        no_tts = free_port()
    base = f"http://127.0.0.1:{port}"
    with (args.out / (name + ".log")).open("w") as log:
        process = subprocess.Popen(["node", "server/index.mjs"], env={
            **os.environ, "MODEL_DIR": models, "TTS_URL": f"http://127.0.0.1:{no_tts}",
            "HOST": "127.0.0.1", "PORT": str(port),
        }, stdout=log, stderr=log)
        try:
            for _ in range(70):
                if process.poll() is not None:
                    raise RuntimeError(f"Node exited: {name}")
                try:
                    if call(base, "/")[0] == 200:
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("App could not start")
            yield base
        finally:
            if process.poll() is None:
                process.terminate()
                try: process.wait(8)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

def query(base):
    status, data = call(base, "/api/guidance", {"context": "atividade", "question": "incluir"})
    assert status == 200 and json.loads(data)["id"] == "ATV-01"
    return status

results = {}
with start("tts-unavailable", model_dir) as url:
    status, heartbeat = call(url, "/api/health")
    assert status == 503 and json.loads(heartbeat) == {"ok": False, "modelFiles": True, "audio": False, "device": "cpu"}
    results["ttsUnavailableHealth"] = status

    barrier = Barrier(2)
    def launch():
        barrier.wait()
        return call(url, "/api/describe", photo, "image/png")
    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = [pool.submit(launch) for _ in range(2)]
        answers = sorted((job.result() for job in tasks), key=lambda x: x[0])
    assert [x[0] for x in answers] == [200, 429], answers
    assert json.loads(answers[0][1])["translated"] and "andamento" in json.loads(answers[1][1])["error"]
    results["simultaneousPhotoRequests"] = [200, 429]
    speech, speech_body = call(url, "/api/speak", {"text": "Uma xícara de café."})
    assert speech == 502 and "serviço de voz" in json.loads(speech_body)["error"], speech_body
    results["speechWithAudioServiceStopped"] = speech
    results["guidanceWithAudioServiceStopped"] = query(url)

    if args.chromium:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=args.chromium, headless=True,
                                        args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.goto(url)
            page.get_by_label("Arquivo da imagem").set_input_files("examples/cafe.png")
            page.get_by_role("button", name="Gerar descrição e tradução").click()
            page.get_by_label("Tradução editável").wait_for(timeout=120_000)
            page.get_by_role("button", name="Gerar áudio em português").click()
            page.get_by_role("alert").get_by_text("Não foi possível gerar o áudio", exact=False).wait_for(timeout=20_000)
            page.get_by_label("Como a imagem será usada?").select_option("atividade")
            page.get_by_label("O que tu queres saber?").select_option("incluir")
            page.get_by_role("button", name="Consultar base").click()
            page.get_by_text("ORIENTAÇÃO ATV-01", exact=True).wait_for()
            page.screenshot(path=args.out / "audio-indisponivel.png", full_page=True)
            results["uiShowsRecoverableSpeechError"] = True
            browser.close()

with tempfile.TemporaryDirectory(prefix="clara-no-models-") as empty:
    with start("models-unavailable", empty) as url:
        health, raw = call(url, "/api/health")
        assert health == 503 and not json.loads(raw)["modelFiles"], raw
        status, raw = call(url, "/api/describe", photo, "image/png")
        assert status == 503 and "modelos locais" in json.loads(raw)["error"], raw
        results["photoWithModelFilesMissing"] = status
        results["guidanceWithModelFilesMissing"] = query(url)

(args.out / "resilience.json").write_text(json.dumps(results, indent=2) + "\n")
print(json.dumps(results, indent=2))
