"""Permalink (Begrenzen), Presets (Schnellstart) und Zufalls-Seed-Button.

Alle Regler der Seitenleiste stehen in SETTING_SPECS; die gewählte Ansicht (Reiter) steht zusätzlich in der Adresszeile (`ansicht`), gehört aber nicht zur
Szenario-Markierung der Presets."""

import random
from dataclasses import dataclass

import streamlit as st

import mpa_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    kind: str  # "int", "float", "str", "list"
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple | None = None


SETTING_SPECS = {
    "k_slider": SettingSpec("k", "int", C.DEFAULT_K, C.K_MIN, C.K_MAX),
    "anteil_slider": SettingSpec("anteil", "int", C.DEFAULT_ANTEIL, C.ANTEIL_MIN, C.ANTEIL_MAX),
    "last_slider": SettingSpec("last", "float", C.DEFAULT_LAST, C.LAST_MIN, C.LAST_MAX),
    "regeln": SettingSpec("regeln", "list", list(C.DEFAULT_REGELN), options=tuple(C.REGELN)),
    "t_select": SettingSpec("t", "float", C.DEFAULT_T, options=C.T_WERTE),
    "ell_select": SettingSpec("ell", "str", C.DEFAULT_ELL, options=C.ELL_WERTE),
    "angabe_art": SettingSpec("angabe", "str", C.DEFAULT_ANGABE, options=tuple(C.ANGABE_NAMEN)),
    "bsp_angabe": SettingSpec("bsp", "str", C.DEFAULT_BSP, options=tuple(C.BSP_ANGABEN)),
    "misch_select": SettingSpec("lage", "str", C.DEFAULT_LAGE, options=tuple(C.LAGE_NAMEN)),
    "streuung_select": SettingSpec("streuung", "str", "exponentiell", options=tuple(C.STREUUNG_NAMEN)),
    "seed_input": SettingSpec("seed", "int", C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {
    "k": "k_slider", "anteil": "anteil_slider", "last": "last_slider", "regeln": "regeln", "t": "t_select", "ell": "ell_select",
    "angabe": "angabe_art", "bsp": "bsp_angabe", "lage": "misch_select", "streuung": "streuung_select", "seed": "seed_input",
}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = list(spec.default) if spec.kind == "list" else spec.default
    st.session_state.setdefault("ansicht", C.ANSICHTEN[0])


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def coerce(spec: SettingSpec, raw: str):
    """Text aus der Adresszeile -> Wert, begrenzt auf die Reglergrenzen bzw. die erlaubten Optionen; ungültig -> ValueError."""
    if spec.kind == "int":
        v = int(float(raw))
    elif spec.kind == "float":
        v = float(raw)
    elif spec.kind == "list":
        v = [x for x in raw.split(",") if x][:4]
        if not v or any(x not in spec.options for x in v):
            raise ValueError(raw)
        return v
    else:
        v = raw
    if spec.options is not None and v not in spec.options:
        raise ValueError(raw)
    if spec.lo is not None:
        v = max(spec.lo, v)
    if spec.hi is not None:
        v = min(spec.hi, v)
    return v


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen und erlaubten Optionen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                st.session_state[state_key] = coerce(spec, str(qp[spec.url_param]))
            except (ValueError, TypeError):
                continue
    if "ansicht" in qp and qp["ansicht"] in C.ANSICHTEN:
        st.session_state["ansicht"] = qp["ansicht"]
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            text = ",".join(value) if isinstance(value, list) else str(value)
            st.query_params[SETTING_SPECS[state_key].url_param] = text
        st.query_params["ansicht"] = st.session_state.get("ansicht", C.ANSICHTEN[0])
    except Exception:
        pass


def apply_preset(name):
    p = C.PRESETS[name]
    for key, state_key in PRESET_KEYS.items():
        if key in p:
            st.session_state[state_key] = list(p[key]) if isinstance(p[key], list) else p[key]
    st.session_state["ansicht"] = C.ANSICHTEN[p["ansicht"]]


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen Standardwert) mit dem Session State.
    Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS, dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das
    für jeden Regler). Die gewählte Ansicht gehört nicht dazu: sie ist keine Einstellung des Szenarios."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
