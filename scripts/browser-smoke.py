"""UI smoke in Chromium with real model services already started."""
from pathlib import Path
import argparse
import json
import wave
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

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
    expect(page).to_have_title("ViraFrase | Descrição de imagens didáticas")
    brand = page.get_by_role("link", name="ViraFrase, início")
    expect(brand).to_be_visible()
    assert brand.locator("img").evaluate("img => img.complete && img.naturalWidth > 0")
    panel = page.get_by_role("dialog", name="Tua primeira descrição")
    panel.wait_for(state="visible")
    page.screenshot(path=a.out / "guia-primeiro-acesso.png")
    panel.get_by_role("button", name="Pular guia").click()
    panel.wait_for(state="hidden")
    page.reload(wait_until="networkidle")
    assert not panel.is_visible()
    page.screenshot(path=a.out / "interface-biblioteca.png", full_page=True)
    page.get_by_role("button", name="Guia rápido").click()
    panel.wait_for(state="visible")
    page.keyboard.press("Escape")
    panel.wait_for(state="hidden")
    assert page.get_by_role("button", name="Guia rápido").evaluate("(element) => element === document.activeElement")
    page.get_by_role("link", name="Sobre e como usar").click()
    page.get_by_role("heading", name="O que não faz").wait_for()
    cards = page.locator(".example-card")
    assert cards.count() == 6
    for card in cards.all():
        card.click()
        expect(card).to_have_attribute("aria-pressed", "true")
        page.get_by_alt_text("Prévia do arquivo escolhido").wait_for()
    page.get_by_role("button", name="Xícara de café").click()
    page.get_by_alt_text("Prévia do arquivo escolhido").wait_for()
    page.get_by_text("Imagem selecionada: Xícara de café", exact=True).wait_for()
    page.get_by_role("button", name="Gerar descrição e tradução").click()
    page.get_by_label("Tradução editável").wait_for(timeout=120_000)
    original = page.locator("[lang=en]").inner_text()
    draft = page.get_by_label("Tradução editável")
    raw = draft.input_value()
    assert original and raw and original.lower() != raw.lower()
    # Review is part of the product; keep the model's actual output in the report.
    draft.fill("Uma xícara de café sobre uma mesa.")
    with page.expect_response("**/api/speak") as pt_call:
        page.get_by_role("button", name="Português", exact=True).click()
    pt_response = pt_call.value
    assert pt_response.headers.get("x-audio-language") == "pt-BR"
    assert pt_response.request.post_data_json == {"text": "Uma xícara de café sobre uma mesa.", "language": "pt-BR"}
    page.locator("audio").wait_for(timeout=60_000)
    expect(page.locator("audio")).to_have_js_property("readyState", 4, timeout=20_000)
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
    with page.expect_response("**/api/translate-to-english", timeout=120_000) as translation_call:
        with page.expect_response("**/api/speak", timeout=120_000) as en_call:
            page.get_by_role("button", name="Inglês", exact=True).click()
    translation = translation_call.value
    assert translation.ok
    assert translation.request.post_data_json == {"text": "Uma xícara de café sobre uma mesa."}
    spoken_english = translation.json()["english"]
    assert "cup" in spoken_english.lower() and "coffee" in spoken_english.lower()
    expect(page.get_by_label("Texto da narração em inglês")).to_have_value(spoken_english)
    expect(page.locator("p.English")).to_have_text(original)
    en_response = en_call.value
    assert en_response.headers.get("x-audio-language") == "en-US"
    assert en_response.request.post_data_json == {"text": spoken_english, "language": "en-US"}
    page.get_by_label("Áudio da descrição em inglês").wait_for()
    expect(page.locator("audio")).to_have_js_property("readyState", 4, timeout=20_000)
    with page.expect_download() as dl:
        page.get_by_role("link", name="Baixar WAV").click()
    assert dl.value.suggested_filename.endswith("-en-us.wav")
    dl.value.save_as(a.out / "english-caption.wav")
    with wave.open(str(a.out / "english-caption.wav")) as wav:
        assert wav.getnframes() / wav.getframerate() > 0.15
    assert (a.out / "english-caption.wav").read_bytes() != (a.out / "descricao-revisada.wav").read_bytes()
    revised_english = "A cup of coffee on a saucer."
    page.get_by_label("Texto da narração em inglês").fill(revised_english)
    expect(page.get_by_label("Áudio da descrição em inglês")).to_have_count(0)
    with page.expect_response("**/api/speak") as edited_en_call:
        page.get_by_role("button", name="Gerar áudio com este inglês", exact=True).click()
    assert edited_en_call.value.ok
    assert edited_en_call.value.request.post_data_json == {"text": revised_english, "language": "en-US"}
    expect(draft).to_have_value("Uma xícara de café sobre uma mesa.")
    expect(page.get_by_label("Áudio da descrição em inglês")).to_have_js_property("readyState", 4, timeout=20_000)
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=a.out / "interface-audio-bilingue.png", full_page=True)
    draft.fill("Uma caneca de café.")
    expect(page.get_by_label("Áudio da descrição em inglês")).to_have_count(0)
    expect(page.locator(".spoken-english")).to_have_count(0)
    page.get_by_label("Como a imagem será usada?").select_option("decorativa")
    page.get_by_role("button", name="Consultar base").click()
    page.get_by_text("ORIENTAÇÃO DEC-01", exact=True).wait_for()
    page.get_by_label("O que tu queres saber?").select_option("posicao")
    page.get_by_role("button", name="Consultar base").click()
    page.get_by_text("SEM REGISTRO PARA ESTA CONSULTA", exact=True).wait_for()
    # A photo supplied by the user replaces the example and disappears on reload.
    page.get_by_label("Arquivo da imagem").set_input_files("examples/chelsea.png")
    page.get_by_text("Imagem selecionada: chelsea.png", exact=True).wait_for()
    assert not page.get_by_label("Tradução editável").is_visible()
    assert page.locator('.example-card[aria-pressed="true"]').count() == 0
    page.get_by_role("button", name="Gerar descrição e tradução").click()
    page.get_by_label("Tradução editável").wait_for(timeout=120_000)
    assert page.locator("[lang=en]").inner_text() != original
    page.reload(wait_until="networkidle")
    assert not page.get_by_alt_text("Prévia do arquivo escolhido").is_visible()
    assert not page.get_by_label("Tradução editável").is_visible()
    assert page.evaluate("Object.keys(localStorage)") == ["virafrase.guia-v1"]
    assert not errors, errors
    small = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    if a.loopback_only: small.route("**/*", guard)
    small.goto(a.base)
    small.get_by_role("button", name="Pular guia").click()
    assert small.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    small.screenshot(path=a.out / "mobile.png", full_page=True)
    assert not external, external
    (a.out / "browser-smoke.json").write_text(json.dumps({
        "image": "examples/cafe.png", "original": original, "automaticTranslation": raw,
        "editedForAudio": "Uma xícara de café sobre uma mesa.", "wavDecoded": True, "audioLanguages": ["pt-BR", "en-US"], "englishFromEditedPortuguese": spoken_english, "englishReviewedBeforeNewWav": revised_english,
        "contextChange": ["ATV-01", "DEC-01"], "noHit": True, "mobileNoHorizontalOverflow": True,
        "fixedExamples": 6, "firstRunGuideCanBeDismissedAndReopened": True,
        "uploadedPhotoNotRestoredAfterReload": True,
        "browserVersion": browser.version, "browserErrors": errors,
        "browserLoopbackOnly": a.loopback_only, "externalPageRequests": external,
    }, ensure_ascii=False, indent=2) + "\n")
    browser.close()
