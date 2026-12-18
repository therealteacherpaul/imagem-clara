"""Capture all nine real UI outcomes and check two invalid API payloads."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

p = argparse.ArgumentParser()
p.add_argument("--base", default="http://127.0.0.1:3000")
p.add_argument("--chromium")
p.add_argument("--out", type=Path, default=Path(".runtime/sqlite-matrix"))
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=True)

expected = {
    "atividade": {"incluir": "ATV-01", "posicao": "ATV-02", "alt": "ATV-03"},
    "apoio": {"incluir": "APO-01", "posicao": None, "alt": "APO-03"},
    "decorativa": {"incluir": "DEC-01", "posicao": None, "alt": "DEC-03"},
}
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=a.chromium)
    page = browser.new_page(viewport={"width": 1080, "height": 1240}, device_scale_factor=2)
    page.goto(a.base, wait_until="networkidle")
    page.get_by_role("button", name="Pular guia").click()
    options = page.request.get(a.base + "/api/guidance/options").json()
    assert set(expected) == {x["id"] for x in options["contexts"]}
    panel = page.get_by_role("region", name="Orientações para revisar")
    submit = panel.get_by_role("button", name="Consultar base")
    expect(submit).to_be_disabled()
    rows = []
    for context in options["contexts"]:
        expect(page.get_by_label("Como a imagem será usada?")).to_be_enabled()
        page.get_by_label("Como a imagem será usada?").select_option(context["id"])
        assert set(expected[context["id"]]) == {q["id"] for q in options["questions"]}
        for q in options["questions"]:
            page.get_by_label("O que tu queres saber?").select_option(q["id"])
            with page.expect_response("**/api/guidance") as hit:
                submit.click()
            response = hit.value
            result = response.json()
            ref = expected[context["id"]][q["id"]]
            assert response.status == 200 and result["valid"] is True
            assert result["found"] is (ref is not None) and result.get("id") == ref
            heading = f"ORIENTAÇÃO {ref}" if ref else "SEM REGISTRO PARA ESTA CONSULTA"
            answer = panel.get_by_role("status").filter(has_text=heading)
            expect(answer.get_by_text(heading, exact=True)).to_be_visible()
            expect(answer.get_by_text(result["answer"], exact=True)).to_be_visible()
            link = answer.get_by_role("link", name=result["source"]["label"])
            expect(link).to_have_attribute("href", result["source"]["url"])
            if not ref:
                assert result["source"]["url"] == "https://www.w3.org/WAI/tutorials/images/"
            tag = context["id"] + "-" + q["id"]
            full = f"{tag}.png"
            card = f"{tag}-resposta.png"
            panel.screenshot(path=a.out / full, animations="disabled")
            answer.screenshot(path=a.out / card, animations="disabled")
            rows.append({**result, "contextId": context["id"], "questionId": q["id"],
                         "httpStatus": response.status, "fullScreenshot": full, "answerScreenshot": card})
    invalid = []
    for label, payload in (("Contexto fora da lista", {"context": "outro", "question": "incluir"}),
                           ("Pergunta fora da lista", {"context": "atividade", "question": "outra"})):
        returned = page.request.post(a.base + "/api/guidance", data=payload)
        assert returned.status == 400 and returned.json().get("error")
        invalid.append({"case": label, "payload": payload, "httpStatus": returned.status,
                        "error": returned.json()["error"]})
    browser.close()
report = {"rows": rows, "invalid": invalid, "withRecord": sum(r["found"] for r in rows),
          "withoutRecord": sum(not r["found"] for r in rows), "environment": "Chrome no macOS; aplicativo em Docker local"}
assert len(rows) == 9 and report["withRecord"] == 7 and report["withoutRecord"] == 2
(a.out / "matriz.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(f"{len(rows)} combinações, {report['withRecord']} com ficha, {report['withoutRecord']} sem ficha; 2 entradas inválidas rejeitadas.")
