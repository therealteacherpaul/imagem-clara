"""Record the actual Chromium viewport and app-generated speech; no narration."""
import argparse
import base64
import json
import subprocess
import time
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

p = argparse.ArgumentParser()
p.add_argument("--chromium", required=True)
p.add_argument("--out", type=Path, default=Path(".runtime/technical-demo"))
p.add_argument("--base", default="http://127.0.0.1:3000")
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=True)
frames = []
marks = {}

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=a.chromium, headless=True,
                                args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
    page = browser.new_page(viewport={"width": 1280, "height": 1040}, accept_downloads=True)
    page.goto(a.base, wait_until="networkidle")
    skip_guide = page.get_by_role("button", name="Pular guia")
    if skip_guide.is_visible():
        skip_guide.click()
    session = page.context.new_cdp_session(page)
    started = time.monotonic()

    def frame(event):
        frames.append((time.monotonic() - started, event["data"]))
        session.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})
    def step(label):
        marks[label] = round(time.monotonic() - started, 3)

    session.on("Page.screencastFrame", frame)
    session.send("Page.startScreencast", {"format": "jpeg", "quality": 82, "maxWidth": 1280, "maxHeight": 1040})
    page.wait_for_timeout(2200)
    step("upload")
    page.get_by_label("Arquivo da imagem").set_input_files("examples/cafe.png")
    page.wait_for_timeout(1800)
    step("request_description")
    page.get_by_role("button", name="Gerar descrição e tradução").click()
    page.get_by_label("Tradução editável").wait_for(timeout=120_000)
    step("model_result")
    page.get_by_label("Tradução editável").scroll_into_view_if_needed()
    page.wait_for_timeout(4100)
    page.get_by_label("Tradução editável").fill("Uma xícara de café sobre uma mesa.")
    step("human_edit")
    page.wait_for_timeout(2400)
    page.get_by_role("button", name="Português", exact=True).click()
    page.locator("audio").wait_for(timeout=60_000)
    expect(page.locator("audio")).to_have_js_property("readyState", 4, timeout=20_000)
    with page.expect_download() as download:
        page.get_by_role("link", name="Baixar WAV").click()
    wave_path = a.out / "audio-real.wav"
    download.value.save_as(wave_path)
    page.locator("audio").evaluate("player => player.play()")
    step("play_audio")
    page.wait_for_timeout(4200)
    page.get_by_label("Como a imagem será usada?").select_option("atividade")
    page.get_by_label("O que tu queres saber?").select_option("incluir")
    page.get_by_role("button", name="Consultar base").click()
    page.get_by_text("ORIENTAÇÃO ATV-01", exact=True).wait_for()
    step("activity_guidance")
    page.wait_for_timeout(4400)
    page.get_by_label("Como a imagem será usada?").select_option("decorativa")
    page.get_by_role("button", name="Consultar base").click()
    page.get_by_text("ORIENTAÇÃO DEC-01", exact=True).wait_for()
    step("decorative_guidance")
    page.wait_for_timeout(4000)
    page.get_by_label("O que tu queres saber?").select_option("posicao")
    page.get_by_role("button", name="Consultar base").click()
    page.get_by_text("SEM REGISTRO PARA ESTA CONSULTA", exact=True).wait_for()
    step("not_found")
    page.wait_for_timeout(3500)
    step("end")
    session.send("Page.stopScreencast")
    browser.close()

assert len(frames) >= 12, len(frames)
frames = [(t, data) for t, data in frames if t < marks["end"]]
timeline = []
first = frames[0][0]
for i, (t, data) in enumerate(frames):
    frame_path = a.out / f"frame-{i:05d}.jpg"
    frame_path.write_bytes(base64.b64decode(data))
    end = frames[i+1][0] if i+1 < len(frames) else marks["end"]
    timeline += [f"file '{frame_path.name}'", f"duration {max(end-t, 0.004):.5f}"]
timeline.append(f"file 'frame-{len(frames)-1:05d}.jpg'")
timeline_path = a.out / "frames.ffconcat"
timeline_path.write_text("ffconcat version 1.0\n" + "\n".join(timeline) + "\n")
audio_delay = round((marks["play_audio"]-first)*1000)
out = a.out / "Imagem Clara - demonstracao tecnica.mp4"
subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(timeline_path),
                "-i",str(wave_path),"-vf","fps=25,format=yuv420p","-af",f"adelay={audio_delay}:all=1,apad",
                "-t",str(round(marks["end"]-first,3)),"-shortest","-c:v","libx264","-crf","21","-preset","fast",
                "-c:a","aac","-b:a","128k","-movflags","+faststart",str(out)], check=True)
evidence = {"kind":"real Chromium screencast", "containsNarration":False,
            "audio":"real WAV downloaded from the running app; synced to playback",
            "framesCaptured":len(frames), "durationSeconds":round(marks["end"]-first,3),
            "timelineSeconds":{k:round(v-first,3) for k,v in marks.items()}}
(a.out / "demo-timeline.json").write_text(json.dumps(evidence, indent=2) + "\n")
print(json.dumps(evidence, indent=2))
