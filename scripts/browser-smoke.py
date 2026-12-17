"""UI smoke in Chromium with real model services already started."""
from pathlib import Path
import argparse
import json
import wave
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

p = argparse.ArgumentParser()
p.add_argument("--base", default="http://127.0.0.1:3000")
p.add_argument("--chromium")
p.add_argument("--loopback-only", action="store_true")
p.add_argument("--out", type=Path, default=Path(".runtime/browser-smoke"))
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=True)
errors = []
external = []
def guard(route):
    parsed = urlparse(route.request.url)
    if parsed.scheme in ("http", "https") and parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        external.append(parsed.hostname)
        route.abort()
    else:
        route.continue_()

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=a.chromium, headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--disable-background-networking"])
    context = browser.new_context(viewport={"width": 1440, "height": 1120}, accept_downloads=True)
    if a.loopback_only: context.route("**/*", guard)
    page = context.new_page()
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(a.base, wait_until="networkidle")
    page.get_by_label("Arquivo da imagem").set_input_files("examples/cafe.png")
    page.get_by_role("button", name="Gerar descrição e tradução").click()
    page.get_by_label("Tradução editável").wait_for(timeout=120_000)
    original = page.locator("[lang=en]").inner_text()
    draft = page.get_by_label("Tradução editável")
    raw = draft.input_value()
    assert original and raw and original.lower() != raw.lower()
    # Review is part of the product; keep the model's actual output in the report.
    draft.fill("Uma xícara de café sobre uma mesa.")
    page.get_by_role("button", name="Gerar áudio em português").click()
    page.locator("audio").wait_for(timeout=60_000)
    page.wait_for_function("document.querySelector('audio')?.readyState >= 2", timeout=20_000)
    with page.expect_download() as dl:
        page.get_by_role("link", name="Baixar WAV").click()
    dl.value.save_as(a.out / "descricao-revisada.wav")
    with wave.open(str(a.out / "descricao-revisada.wav")) as wav:
        assert wav.getnframes() / wav.getframerate() > 0.15
    page.get_by_label("Como a imagem será usada?").select_option("atividade")
    page.get_by_label("O que tu queres saber?").select_option("incluir")
    page.get_by_role("button", name="Consultar base").click()
    page.get_by_text("ORIENTAÇÃO ATV-01", exact=True).wait_for()
    page.screenshot(path=a.out / "interface.png", full_page=True)
    page.get_by_label("Como a imagem será usada?").select_option("decorativa")
    page.get_by_role("button", name="Consultar base").click()
    page.get_by_text("ORIENTAÇÃO DEC-01", exact=True).wait_for()
    page.get_by_label("O que tu queres saber?").select_option("posicao")
    page.get_by_role("button", name="Consultar base").click()
    page.get_by_text("SEM REGISTRO PARA ESTA CONSULTA", exact=True).wait_for()
    assert not errors, errors
    small = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    if a.loopback_only: small.route("**/*", guard)
    small.goto(a.base)
    assert small.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    small.screenshot(path=a.out / "mobile.png", full_page=True)
    assert not external, external
    (a.out / "browser-smoke.json").write_text(json.dumps({
        "image": "examples/cafe.png", "original": original, "automaticTranslation": raw,
        "editedForAudio": "Uma xícara de café sobre uma mesa.", "wavDecoded": True,
        "contextChange": ["ATV-01", "DEC-01"], "noHit": True, "mobileNoHorizontalOverflow": True,
        "browserVersion": browser.version, "browserErrors": errors,
        "browserLoopbackOnly": a.loopback_only, "externalPageRequests": external,
    }, ensure_ascii=False, indent=2) + "\n")
    browser.close()
