"""Presets: Vollständigkeit, gültige Werte, Permalink-Begrenzung; jedes Preset rechnet in seiner Ansicht ohne Fehler."""

import pytest

import mpa_constants as C
import mpa_evaluation as E
import mpa_presets as P


def test_jedes_preset_hat_hilfetext_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS) | {"ansicht"}, name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_reglergrenzen_und_optionen():
    for name, p in C.PRESETS.items():
        spec = P.SETTING_SPECS
        assert C.K_MIN <= p["k"] <= C.K_MAX and C.ANTEIL_MIN <= p["anteil"] <= C.ANTEIL_MAX and C.LAST_MIN <= p["last"] <= C.LAST_MAX, name
        assert 0 <= p["seed"] <= C.SEED_MAX and 0 <= p["ansicht"] < len(C.ANSICHTEN)
        assert 1 <= len(p["regeln"]) <= 4 and all(r in C.REGELN for r in p["regeln"])
        assert p["t"] in C.T_WERTE and p["ell"] in C.ELL_WERTE and p["angabe"] in C.ANGABE_NAMEN and p["bsp"] in C.BSP_ANGABEN
        assert p["lage"] in C.LAGE_NAMEN and p["streuung"] in C.STREUUNG_NAMEN
        assert set(spec) == {"k_slider", "anteil_slider", "last_slider", "regeln", "t_select", "ell_select", "angabe_art", "bsp_angabe", "misch_select", "streuung_select", "seed_input"}


def test_setting_specs_decken_jeden_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_standardwerte_sind_das_erste_preset():
    erstes = next(iter(C.PRESETS.values()))
    for key, state_key in P.PRESET_KEYS.items():
        spec = P.SETTING_SPECS[state_key]
        soll = list(spec.default) if spec.kind == "list" else spec.default
        assert erstes[key] == soll, key
    assert erstes["ansicht"] == 0


def test_coerce_begrenzt_und_lehnt_ungueltiges_ab():
    s = P.SETTING_SPECS
    assert P.coerce(s["k_slider"], "999") == C.K_MAX and P.coerce(s["k_slider"], "1") == C.K_MIN
    assert P.coerce(s["last_slider"], "12.5") == C.LAST_MIN
    assert P.coerce(s["regeln"], "fcfs,ff") == ["fcfs", "ff"]
    assert P.coerce(s["regeln"], "fcfs,ff,age,res,easy,msf") == ["fcfs", "ff", "age", "res"]  # höchstens vier
    for schlecht in ("", "quatsch"):
        with pytest.raises(ValueError):
            P.coerce(s["regeln"], schlecht)
    with pytest.raises(ValueError):
        P.coerce(s["t_select"], "3")
    with pytest.raises(ValueError):
        P.coerce(s["misch_select"], "x")


def test_preset_fuellen_schadet_ist_die_lage_16_20_prozent_481():
    p = C.PRESETS["Füllen schadet (Ausnahme)"]
    assert (p["k"], p["anteil"], p["last"]) == (16, 20, 48.1)
    assert E.lage_eins_oder_k(p["k"], p["anteil"] / 100).grenze() > p["last"] / 100  # unter der Grenze


def test_preset_fuellen_hilft_ist_die_lage_8_50_prozent_534():
    p = C.PRESETS["Füllen hilft"]
    assert (p["k"], p["anteil"], p["last"]) == (8, 50, 53.4)


def test_preset_nach_dem_stau_liegt_ueber_der_grenze_und_ist_vorgerechnet():
    p = C.PRESETS["Nach dem Stau"]
    assert E.naechste_last(p["last"]) == 70
    assert E.LAGEN[p["lage"]].grenze() < p["last"] / 100


def test_hilfetext_nach_dem_stau_nennt_die_exakte_grenze():
    g = E.LAGEN["k8_halb"].grenze()
    assert E.prozent(g) in C.PRESET_HELP["Nach dem Stau"]
