"""End-to-end-Prüfung mit Streamlits AppTest: jede Ansicht, jedes Preset, jeder Regler an seinen Grenzen, jede Regel einzeln.

Prüft, dass kein Python-Fehler auftritt (insbesondere `StreamlitDuplicateElementId` bei mehreren Diagrammen ohne eigenen Schlüssel und `StreamlitAPIException` bei Reglern
mit berechneten Grenzen) und dass jede Ansicht ein Urteil (Hinweiskasten) zeigt."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import mpa_constants as C
import mpa_presets as P

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen


def _app(ansicht=None, **werte) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    if ansicht is not None:
        at.session_state["ansicht"] = ansicht
    for key, wert in werte.items():
        at.session_state[key] = wert
    at.run(timeout=TIMEOUT)
    assert not at.exception, (ansicht, werte, [str(e.value)[:400] for e in at.exception])
    return at


def _kasten(at):
    return [x.value for x in list(at.info) + list(at.warning) + list(at.success)]


def test_app_laedt_ohne_fehler_mit_titel_und_einleitung():
    at = _app()
    assert at.title[0].value.endswith("Große Aufträge neben kleinen: füllen, sperren oder reservieren?")
    assert any("Der älteste Auftrag braucht alle acht Server" in m.value for m in at.markdown)


@pytest.mark.parametrize("ansicht", C.ANSICHTEN)
def test_jede_ansicht_laedt_und_zeigt_ein_urteil(ansicht):
    at = _app(ansicht)
    assert any(len(t) > 40 for t in _kasten(at))
    assert any(c.value for c in at.caption)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, (name, [str(e.value)[:400] for e in at.exception])
    assert at.radio(key="ansicht").value == C.ANSICHTEN[C.PRESETS[name]["ansicht"]]


@pytest.mark.parametrize("ansicht", C.ANSICHTEN)
@pytest.mark.parametrize("key", ["k_slider", "anteil_slider", "last_slider"])
@pytest.mark.parametrize("kante", ["min", "max"])
def test_regler_an_den_grenzen(ansicht, key, kante):
    at = _app(ansicht)
    regler = at.sidebar.slider(key=key)
    regler.set_value(regler.min if kante == "min" else regler.max).run(timeout=TIMEOUT)
    assert not at.exception, (ansicht, key, kante, [str(e.value)[:400] for e in at.exception])


@pytest.mark.parametrize("ansicht", C.ANSICHTEN)
@pytest.mark.parametrize("regel", list(C.REGELN))
def test_jede_regel_einzeln_in_jeder_ansicht(ansicht, regel):
    at = _app(ansicht, regeln=[regel])
    assert not at.exception


@pytest.mark.parametrize("ansicht", C.ANSICHTEN)
def test_alle_regeln_zusammen_auf_den_maximalen_vier(ansicht):
    at = _app(ansicht, regeln=["fcfs", "ff", "age", "res"], t=20.0)
    assert not at.exception


@pytest.mark.parametrize("key,optionen", [
    ("t_select", C.T_WERTE), ("ell_select", C.ELL_WERTE), ("angabe_art", tuple(C.ANGABE_NAMEN)), ("bsp_angabe", tuple(C.BSP_ANGABEN)),
    ("misch_select", tuple(C.LAGE_NAMEN)), ("streuung_select", tuple(C.STREUUNG_NAMEN)),
])
def test_jede_option_in_jeder_ansicht(key, optionen):
    for ansicht in C.ANSICHTEN:
        for opt in optionen:
            at = _app(ansicht, regeln=["fcfs", "ff", "age", "res"] if ansicht != C.ANSICHTEN[0] else ["ff", "age", "res", "easy"], **{key: opt})
            assert not at.exception, (ansicht, key, opt)


def test_neuer_zufalls_seed_laeuft_fehlerfrei_und_bleibt_im_bereich():
    at = _app(C.ANSICHTEN[1])
    next(b for b in at.sidebar.button if "Neuer Zufalls-Seed" in b.label).click().run(timeout=TIMEOUT)
    assert not at.exception
    assert 0 <= at.sidebar.number_input(key="seed_input").value <= C.SEED_MAX


def test_permalink_uebernimmt_werte_und_begrenzt_sie():
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.query_params["k"] = "999"
    at.query_params["regeln"] = "fcfs,ff,age,res,easy"
    at.query_params["ansicht"] = C.ANSICHTEN[4]
    at.query_params["t"] = "3"  # keine erlaubte Option: wird ignoriert
    at.run(timeout=TIMEOUT)
    assert not at.exception
    assert at.sidebar.slider(key="k_slider").value == C.K_MAX
    assert at.sidebar.multiselect(key="regeln").value == ["fcfs", "ff", "age", "res"]
    assert at.sidebar.selectbox(key="t_select").value == C.DEFAULT_T
    assert at.radio(key="ansicht").value == C.ANSICHTEN[4]


def test_settings_specs_und_widgets_stimmen_ueberein():
    at = _app()
    assert {w.key for art in ("slider", "number_input", "selectbox", "multiselect") for w in getattr(at.sidebar, art) if w.key} == set(P.SETTING_SPECS)
