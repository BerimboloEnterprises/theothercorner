"""The Other Corner - every conflict has more than one corner."""

from __future__ import annotations

import html

import streamlit as st

from bedrock_client import (
    DEFAULT_MODEL_ID,
    DEFAULT_REGION,
    LEVELS,
    BedrockCallError,
    ResponseValidationError,
    generate_json,
    is_access_error,
    validate_outcome,
    validate_perspectives,
)
from prompts import (
    OUTCOME_SYSTEM,
    PERSPECTIVE_SYSTEM,
    PRESETS,
    build_outcome_prompt,
    build_perspective_prompt,
)

st.set_page_config(
    page_title="The Other Corner",
    page_icon="◐",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ACCENTS = ["#F472B6", "#7DD3FC", "#86EFAC"]  # pink, sky, mint: one per stakeholder
LEVEL_COLORS = {"low": "#86EFAC", "moderate": "#FCD34D", "elevated": "#FDA4AF", "high": "#F43F5E"}
DIRECTION_LABEL = {"softens": "softening", "mixed": "mixed", "hardens": "hardening"}

CSS = """
<style>
.stApp{background:radial-gradient(1100px 560px at 88% -8%,rgba(244,114,182,.11),transparent 60%),
radial-gradient(900px 520px at -8% 6%,rgba(125,211,252,.07),transparent 55%),#0B1220;}
header[data-testid="stHeader"]{background:transparent;}
#MainMenu,footer{visibility:hidden;}
.block-container{padding-top:2rem;padding-bottom:4rem;max-width:1180px;}
h1,h2,h3,h4{letter-spacing:-.01em;}
.hero{margin:0 0 .5rem 0;}
.hero .mark{display:inline-block;font-size:.78rem;letter-spacing:.22em;text-transform:uppercase;color:#F472B6;margin-bottom:.4rem;}
.hero h1{font-size:3.2rem;line-height:1.05;margin:0;font-weight:800;color:#F1F5F9;padding:0;}
.hero h1 em{font-style:normal;background:linear-gradient(90deg,#F472B6,#FDA4AF);-webkit-background-clip:text;background-clip:text;color:transparent;}
.tagline{color:#94A3B8;font-size:1.12rem;margin:.45rem 0 0 0;}
.stepper{display:flex;gap:10px;margin:1.3rem 0 1.6rem 0;flex-wrap:wrap;}
.step{display:flex;align-items:center;gap:8px;padding:6px 14px;border-radius:999px;border:1px solid rgba(148,163,184,.18);color:#64748B;font-size:.82rem;}
.step b{display:inline-flex;width:20px;height:20px;border-radius:50%;align-items:center;justify-content:center;font-size:.72rem;background:rgba(148,163,184,.14);color:#94A3B8;}
.step.on{color:#F1F5F9;border-color:rgba(244,114,182,.55);background:rgba(244,114,182,.08);}
.step.on b{background:#F472B6;color:#0B1220;}
.step.done{color:#94A3B8;}
.step.badge{margin-left:auto;color:#7DD3FC;border-color:rgba(125,211,252,.35);background:rgba(125,211,252,.06);font-size:.74rem;}
.section-title{font-size:.78rem;letter-spacing:.18em;text-transform:uppercase;color:#94A3B8;margin:1.6rem 0 .7rem 0;}
.summary{color:#CBD5E1;font-size:1.05rem;border-left:3px solid #F472B6;padding:.2rem 0 .2rem 14px;margin:.2rem 0 1rem 0;}
.card{background:linear-gradient(180deg,rgba(21,31,54,.96),rgba(14,22,40,.96));border:1px solid rgba(148,163,184,.13);
border-top:3px solid var(--accent);border-radius:16px;padding:18px 20px 16px 20px;box-shadow:0 12px 32px rgba(0,0,0,.38);}
.card .tag{font-size:.7rem;letter-spacing:.16em;text-transform:uppercase;color:var(--accent);}
.card h3{margin:.25rem 0 .5rem 0;font-size:1.28rem;color:#F8FAFC;padding:0;}
.card .lead{color:#DCE3EE;font-size:.95rem;line-height:1.5;margin:0 0 .6rem 0;}
.card .lbl{font-size:.68rem;letter-spacing:.14em;text-transform:uppercase;color:#7C8AA5;margin:.7rem 0 .2rem 0;}
.card ul{margin:0;padding-left:1.05rem;color:#C5CFDF;font-size:.88rem;line-height:1.45;}
.card .blind{margin-top:.75rem;padding:8px 10px;border-radius:10px;background:rgba(255,255,255,.04);color:#C5CFDF;font-size:.84rem;}
.card .blind b{color:var(--accent);font-weight:600;}
.card .hedge{margin-top:.6rem;color:#7C8AA5;font-size:.78rem;font-style:italic;}
.opt{min-height:210px;}
.opt .trade{margin-top:.6rem;color:#94A3B8;font-size:.84rem;}
.opt .trade b{color:#FDA4AF;font-weight:600;}
.yours{background:rgba(244,114,182,.07);border:1px solid rgba(244,114,182,.28);border-radius:14px;padding:14px 18px;color:#E6EAF2;font-size:.95rem;}
.yours b{color:#F472B6;}
.meter{display:inline-flex;align-items:center;gap:4px;}
.meter .seg{width:26px;height:8px;border-radius:4px;background:rgba(148,163,184,.2);}
.meter.sm .seg{width:16px;height:6px;}
.meter .lab{margin-left:10px;font-size:.78rem;letter-spacing:.1em;text-transform:uppercase;font-weight:600;}
.chip{display:inline-block;padding:2px 10px;border-radius:999px;font-size:.7rem;letter-spacing:.08em;text-transform:uppercase;font-weight:600;border:1px solid;}
.banner{background:linear-gradient(135deg,rgba(244,114,182,.10),rgba(125,211,252,.05));border:1px solid rgba(244,114,182,.28);
border-radius:18px;padding:20px 24px;margin-bottom:1rem;}
.banner .q{color:#94A3B8;font-size:.72rem;letter-spacing:.16em;text-transform:uppercase;}
.banner .resp{color:#F8FAFC;font-size:1.15rem;font-weight:600;margin:.25rem 0 .6rem 0;}
.banner .assess{color:#CBD5E1;font-size:.95rem;line-height:1.5;}
.banner .row{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:.9rem;}
.banner .why{color:#94A3B8;font-size:.85rem;max-width:620px;}
.react{margin-top:.2rem;}
.react .quote{color:#E6EAF2;font-size:.93rem;line-height:1.5;margin:.5rem 0;}
.react .inner{color:#8EA0BC;font-size:.82rem;font-style:italic;margin-top:.4rem;}
.react .top{display:flex;justify-content:space-between;align-items:center;gap:8px;}
.alt{background:linear-gradient(180deg,rgba(21,31,54,.96),rgba(14,22,40,.96));border:1px dashed rgba(125,211,252,.45);border-radius:16px;padding:16px 20px;}
.alt .tag{font-size:.7rem;letter-spacing:.16em;text-transform:uppercase;color:#7DD3FC;}
.alt h4{color:#F8FAFC;margin:.2rem 0 .4rem 0;padding:0;font-size:1.1rem;}
.alt p{color:#C5CFDF;font-size:.92rem;margin:.2rem 0;}
.cons li{margin-bottom:.35rem;}
.cmp{background:rgba(15,23,42,.8);border:1px solid rgba(148,163,184,.15);border-radius:18px;padding:18px 22px;}
.cmp table{width:100%;border-collapse:collapse;}
.cmp th{font-size:.7rem;letter-spacing:.14em;text-transform:uppercase;color:#7C8AA5;text-align:left;font-weight:500;padding:4px 8px;}
.cmp td{padding:9px 8px;border-top:1px solid rgba(148,163,184,.1);color:#DCE3EE;font-size:.92rem;vertical-align:middle;}
.cmp .arrow{color:#F472B6;text-align:center;width:36px;}
.cmp .resp-h{color:#F8FAFC;font-weight:600;}
.safety{background:rgba(253,164,175,.10);border:1px solid rgba(253,164,175,.45);color:#FFE4E6;border-radius:12px;padding:12px 16px;margin:.6rem 0;font-size:.92rem;}
.foot{margin-top:2.5rem;color:#64748B;font-size:.78rem;text-align:center;}
.stButton>button{border-radius:12px;border:1px solid rgba(148,163,184,.25);background:rgba(21,31,54,.9);color:#E6EAF2;font-weight:500;}
.stButton>button:hover{border-color:#F472B6;color:#F472B6;}
.stButton>button[kind="primary"]{background:linear-gradient(90deg,#F472B6,#EC4899);border:none;color:#0B1220;font-weight:700;}
.stButton>button[kind="primary"]:hover{color:#0B1220;filter:brightness(1.08);}
.stTextArea textarea,.stTextInput input{background:#0F1A30 !important;border-radius:12px;}
</style>
"""


# --------------------------------------------------------------------------
# HTML helpers (all model text is escaped)
# --------------------------------------------------------------------------


def esc(value: object) -> str:
    """HTML-escape model text and capitalise its first letter."""
    text = str(value)
    text = text[:1].upper() + text[1:]
    return html.escape(text, quote=True)


def ul(items: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


def meter(level: str, small: bool = False, label: bool = True) -> str:
    idx = LEVELS.index(level)
    color = LEVEL_COLORS[level]
    segs = "".join(
        f'<span class="seg" style="background:{color if i <= idx else "rgba(148,163,184,.2)"}"></span>'
        for i in range(len(LEVELS))
    )
    lab = f'<span class="lab" style="color:{color}">{esc(level)}</span>' if label else ""
    return f'<span class="meter{" sm" if small else ""}">{segs}{lab}</span>'


def chip(level: str) -> str:
    c = LEVEL_COLORS[level]
    return f'<span class="chip" style="color:{c};border-color:{c}55;background:{c}14">{esc(level)}</span>'


def stakeholder_card(s: dict, i: int) -> str:
    accent = ACCENTS[i]
    blind = f'<div class="blind"><b>Possible blind spot.</b> {esc(s["blind_spot"])}</div>' if s["blind_spot"] else ""
    hedge = f'<div class="hedge">{esc(s["uncertainty"])}</div>' if s["uncertainty"] else ""
    return (
        f'<div class="card" style="--accent:{accent}">'
        f'<div class="tag">{esc(s["role"] or "Stakeholder")}</div>'
        f'<h3>{esc(s["name"])}</h3>'
        f'<p class="lead">{esc(s["perspective"])}</p>'
        f'<div class="lbl">Possible motivations</div>{ul(s["motivations"])}'
        f'<div class="lbl">Concerns</div>{ul(s["concerns"])}'
        f'<div class="lbl">Unmet needs</div>{ul(s["unmet_needs"])}'
        f"{blind}{hedge}</div>"
    )


def option_card(o: dict, i: int) -> str:
    return (
        f'<div class="card opt" style="--accent:{ACCENTS[i]}">'
        f'<div class="tag">{esc(o["approach"] or f"Option {i + 1}")}</div>'
        f'<h3>{esc(o["title"])}</h3>'
        f'<p class="lead">{esc(o["description"])}</p>'
        + (f'<div class="trade"><b>Trade-off.</b> {esc(o["tradeoff"])}</div>' if o["tradeoff"] else "")
        + "</div>"
    )


def reaction_card(r: dict, i: int) -> str:
    inner = f'<div class="inner">{esc(r["possible_inner_state"])}</div>' if r["possible_inner_state"] else ""
    return (
        f'<div class="card react" style="--accent:{ACCENTS[i]}">'
        f'<div class="top"><div class="tag">{esc(r["stakeholder_name"])}</div>{chip(r["tension"])}</div>'
        f'<div class="quote">{esc(r["likely_reaction"])}</div>'
        f'<div class="lbl">Direction: {esc(DIRECTION_LABEL[r["direction"]])}</div>'
        f"{inner}</div>"
    )


# --------------------------------------------------------------------------
# State and actions
# --------------------------------------------------------------------------


def init_state() -> None:
    defaults = {
        "view": "input",  # input | choose | outcome
        "scenario_text": PRESETS[0]["scenario"],  # compelling default so the first screen is never empty
        "role_text": PRESETS[0]["role"],
        "perspectives": None,
        "scenario_used": "",
        "role_used": "",
        "runs": [],
        "active": None,
        "region": DEFAULT_REGION,
        "model_id": DEFAULT_MODEL_ID,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def pick_preset(preset: dict) -> None:
    st.session_state.scenario_text = preset["scenario"]
    st.session_state.role_text = preset["role"]


def reset_all() -> None:
    st.session_state.view = "input"
    st.session_state.perspectives = None
    st.session_state.runs = []
    st.session_state.active = None


def show_call_error(exc: Exception) -> None:
    msg = str(exc)
    if isinstance(exc, ResponseValidationError) and "content filter" in msg.lower():
        st.error("The model's safety filter blocked this scenario. Try describing it in different words.")
        return
    if isinstance(exc, ResponseValidationError):
        st.error("The model answered, but not in a usable shape. Nothing was lost: please try again.")
        st.caption(f"Details: {msg}")
        return
    if is_access_error(exc):
        st.error("This model is not accessible for this account or region.")
        st.caption("Pick another model or region in the sidebar.")
    elif "Throttling" in msg or "ServiceQuota" in msg:
        st.error("Bedrock is rate limiting requests right now. Wait a few seconds and try again.")
    elif "ExpiredToken" in msg or "credentials" in msg.lower() or "UnrecognizedClient" in msg:
        st.error("AWS credentials are missing or expired. Refresh them and try again.")
    else:
        st.error("Bedrock could not complete the request. Please try again.")
    st.caption(f"Details: {msg}")


def call_model(system: str, user: str, validator, max_tokens: int) -> dict:
    return generate_json(
        system,
        user,
        validator,
        model_id=st.session_state.model_id,
        region=st.session_state.region,
        max_tokens=max_tokens,
    )


def analyse() -> None:
    scenario = st.session_state.scenario_text.strip()
    if len(scenario) < 20:
        st.warning("Describe the conflict in a sentence or two, or pick a preset.")
        return
    try:
        with st.spinner("Finding the other corners..."):
            data = call_model(
                PERSPECTIVE_SYSTEM,
                build_perspective_prompt(scenario, st.session_state.role_text),
                validate_perspectives,
                4000,
            )
    except (BedrockCallError, ResponseValidationError) as exc:
        show_call_error(exc)
        return
    st.session_state.perspectives = data
    st.session_state.scenario_used = scenario
    st.session_state.role_used = st.session_state.role_text
    st.session_state.runs = []
    st.session_state.active = None
    st.session_state.view = "choose"
    st.rerun()


def simulate(label: str, response_text: str) -> None:
    per = st.session_state.perspectives
    try:
        with st.spinner("Simulating how each corner might react..."):
            outcome = call_model(
                OUTCOME_SYSTEM,
                build_outcome_prompt(
                    st.session_state.scenario_used,
                    st.session_state.role_used,
                    per["stakeholders"],
                    response_text,
                ),
                validate_outcome,
                3500,
            )
    except (BedrockCallError, ResponseValidationError) as exc:
        show_call_error(exc)
        return
    st.session_state.runs.append({"label": label, "response": response_text, "outcome": outcome})
    st.session_state.active = len(st.session_state.runs) - 1
    st.session_state.view = "outcome"
    st.rerun()


# --------------------------------------------------------------------------
# Views
# --------------------------------------------------------------------------


def header() -> None:
    view = st.session_state.view
    steps = [("1", "Describe the conflict"), ("2", "See every corner"), ("3", "Choose and compare")]
    current = {"input": 0, "choose": 1, "outcome": 2}[view]
    pills = ""
    for i, (n, text) in enumerate(steps):
        cls = "on" if i == current else ("done" if i < current else "")
        pills += f'<div class="step {cls}"><b>{n}</b>{text}</div>'
    st.markdown(
        '<div class="hero"><div class="mark">◐ A perspective-taking studio</div>'
        '<h1>The <em>Other</em> Corner</h1>'
        '<div class="tagline">Every conflict has more than one corner.</div></div>'
        f'<div class="stepper">{pills}'
        f'<div class="step badge">Amazon Bedrock · {html.escape(st.session_state.model_id)}</div></div>',
        unsafe_allow_html=True,
    )


def view_input() -> None:
    st.markdown('<div class="section-title">Start from a scene</div>', unsafe_allow_html=True)
    cols = st.columns(len(PRESETS))
    for col, preset in zip(cols, PRESETS):
        with col:
            st.button(
                preset["title"],
                key=f"preset_{preset['id']}",
                on_click=pick_preset,
                args=(preset,),
                use_container_width=True,
                help=preset["blurb"],
            )
    st.markdown('<div class="section-title">Or describe your own</div>', unsafe_allow_html=True)
    st.text_area(
        "What is happening?",
        key="scenario_text",
        height=150,
        placeholder="Describe the conflict in a few sentences: who is involved, what happened, what is at stake.",
        label_visibility="collapsed",
    )
    st.text_input("Where do you stand? (optional)", key="role_text", placeholder="e.g. I am the team lead")
    if st.button("Show me the other corners", type="primary"):
        analyse()


def view_choose() -> None:
    per = st.session_state.perspectives
    if per["safety_note"]:
        st.markdown(f'<div class="safety"><b>Please read.</b> {esc(per["safety_note"])}</div>', unsafe_allow_html=True)
    if per["scenario_summary"]:
        st.markdown(f'<div class="summary">{esc(per["scenario_summary"])}</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-title">Three corners, three possible views</div>', unsafe_allow_html=True)
    cols = st.columns(3, gap="medium")
    for i, (col, s) in enumerate(zip(cols, per["stakeholders"])):
        col.markdown(stakeholder_card(s, i), unsafe_allow_html=True)

    if per["your_corner"]:
        st.markdown(
            f'<div class="yours" style="margin-top:1rem"><b>Your corner, too.</b> {esc(per["your_corner"])}</div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-title">How will you respond?</div>', unsafe_allow_html=True)
    cols = st.columns(3, gap="medium")
    for i, (col, o) in enumerate(zip(cols, per["options"])):
        col.markdown(option_card(o, i), unsafe_allow_html=True)
        if col.button("Choose this response", key=f"opt_{i}_{len(st.session_state.runs)}", use_container_width=True):
            simulate(o["title"], o["description"])

    st.markdown('<div class="section-title">Or write your own</div>', unsafe_allow_html=True)
    custom = st.text_area(
        "Your own response",
        key=f"custom_{len(st.session_state.runs)}",
        height=90,
        placeholder="What would you actually say or do?",
        label_visibility="collapsed",
    )
    if st.button("Simulate my response", type="primary"):
        if len(custom.strip()) < 10:
            st.warning("Write a sentence describing what you would say or do.")
        else:
            simulate("Your own response", custom.strip())
    st.button("Start over with a new conflict", on_click=reset_all)


def view_outcome() -> None:
    runs = st.session_state.runs
    run = runs[st.session_state.active]
    out = run["outcome"]
    n = st.session_state.active + 1

    if out["safety_note"]:
        st.markdown(f'<div class="safety"><b>Please read.</b> {esc(out["safety_note"])}</div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="banner">'
        f'<div class="q">Response {n} · {esc(run["label"])}</div>'
        f'<div class="resp">“{esc(run["response"])}”</div>'
        f'<div class="assess">{esc(out["honest_assessment"])}</div>'
        '<div class="row">'
        f'<div><div class="q" style="margin-bottom:6px">Escalation risk (illustrative)</div>{meter(out["escalation_risk"]["level"])}</div>'
        f'<div class="why">{esc(out["escalation_risk"]["rationale"])}</div>'
        "</div></div>",
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-title">How each corner might react</div>', unsafe_allow_html=True)
    cols = st.columns(3, gap="medium")
    names = [s["name"] for s in st.session_state.perspectives["stakeholders"]]
    for i, (col, r) in enumerate(zip(cols, out["reactions"])):
        r = {**r, "stakeholder_name": r["stakeholder_name"] or names[i]}
        col.markdown(reaction_card(r, i), unsafe_allow_html=True)

    left, right = st.columns([1, 1], gap="medium")
    with left:
        st.markdown('<div class="section-title">Unintended consequences</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="card cons" style="--accent:#FCD34D">{ul(out["unintended_consequences"])}</div>',
            unsafe_allow_html=True,
        )
    with right:
        alt = out["alternative_response"]
        st.markdown('<div class="section-title">Another way to respond</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="alt"><div class="tag">Alternative</div>'
            f'<h4>{esc(alt["title"])}</h4><p>{esc(alt["description"])}</p>'
            + (f'<p style="color:#8EA0BC;font-style:italic">{esc(alt["why_it_might_help"])}</p>' if alt["why_it_might_help"] else "")
            + "</div>",
            unsafe_allow_html=True,
        )

    st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 1, 1])
    if c1.button("Try the alternative", type="primary", use_container_width=True):
        simulate(f"Alternative: {alt['title']}", alt["description"])
    if c2.button("Try a different response", use_container_width=True):
        st.session_state.view = "choose"
        st.rerun()
    c3.button("New conflict", on_click=reset_all, use_container_width=True)

    if len(runs) >= 2:
        render_comparison(runs)


def render_comparison(runs: list[dict]) -> None:
    st.markdown('<div class="section-title">Before and after</div>', unsafe_allow_html=True)
    labels = [f"Response {i + 1} · {r['label']}" for i, r in enumerate(runs)]
    c1, c2 = st.columns(2)
    default_b = st.session_state.active
    default_a = default_b - 1 if default_b > 0 else 0
    ia = labels.index(c1.selectbox("Compare", labels, index=default_a, key="cmp_a"))
    ib = labels.index(c2.selectbox("with", labels, index=default_b, key="cmp_b"))
    a, b = runs[ia], runs[ib]
    names = [s["name"] for s in st.session_state.perspectives["stakeholders"]]

    rows = ""
    for i, name in enumerate(names):
        ra, rb = a["outcome"]["reactions"][i], b["outcome"]["reactions"][i]
        rows += (
            f'<tr><td style="color:{ACCENTS[i]};font-weight:600">{esc(name)}</td>'
            f'<td>{chip(ra["tension"])}<div style="color:#8EA0BC;font-size:.8rem;margin-top:4px">{esc(DIRECTION_LABEL[ra["direction"]])}</div></td>'
            '<td class="arrow">→</td>'
            f'<td>{chip(rb["tension"])}<div style="color:#8EA0BC;font-size:.8rem;margin-top:4px">{esc(DIRECTION_LABEL[rb["direction"]])}</div></td></tr>'
        )
    ea, eb = a["outcome"]["escalation_risk"]["level"], b["outcome"]["escalation_risk"]["level"]
    st.markdown(
        '<div class="cmp"><table>'
        f'<tr><th>Corner</th><th class="resp-h">Response {ia + 1}</th><th></th><th class="resp-h">Response {ib + 1}</th></tr>'
        f'<tr><td style="font-weight:600">Escalation risk</td><td>{meter(ea, small=True)}</td><td class="arrow">→</td><td>{meter(eb, small=True)}</td></tr>'
        f"{rows}"
        f'<tr><td style="font-weight:600">What was said or done</td>'
        f'<td style="font-size:.85rem;color:#C5CFDF">{esc(a["response"])}</td><td></td>'
        f'<td style="font-size:.85rem;color:#C5CFDF">{esc(b["response"])}</td></tr>'
        "</table></div>",
        unsafe_allow_html=True,
    )


def sidebar() -> None:
    with st.sidebar:
        st.markdown("**Bedrock settings**")
        st.text_input("Region", key="region")
        st.text_input("Model or inference profile ID", key="model_id")
        st.caption("Credentials come from the local AWS credential chain.")


def main() -> None:
    init_state()
    st.markdown(CSS, unsafe_allow_html=True)
    sidebar()
    header()
    {"input": view_input, "choose": view_choose, "outcome": view_outcome}[st.session_state.view]()
    st.markdown(
        '<div class="foot">Illustrative simulations to help you think, not predictions. '
        "Perspectives are plausible hypotheses, not facts about real people. "
        "Empathy is not agreement.</div>",
        unsafe_allow_html=True,
    )


main()
