"""
app.py -- DD Toolkit: a web wrapper around four standalone valuation/DD
scripts (Financial-Model-Validator, Financial-Analysis, Parametrized-DCF,
WACC-Builder), so they can be used without touching Python or a terminal.

Run locally:
    streamlit run app.py
"""

import os
import sys
from datetime import datetime

import streamlit as st
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "engines"))

from modules import adapters, emailer

st.set_page_config(page_title="DD Toolkit", layout="centered")

st.markdown("""
<style>
div[data-testid="stMetric"] { background: rgba(127,127,127,0.06); border-radius: 8px; padding: 10px 14px; }
.block-container { padding-top: 2rem; }
</style>
""", unsafe_allow_html=True)

TEMPLATES_DIR = os.path.join(ROOT, "templates")


def _template_bytes(filename):
    path = os.path.join(TEMPLATES_DIR, filename)
    with open(path, "rb") as f:
        return f.read()


# ---------------------------------------------------------------------------
# Render helpers -- one per module, turns the engine's result object into UI
# ---------------------------------------------------------------------------

def render_validator(report):
    n_err, n_warn = len(report.errors), len(report.warnings)
    cols = st.columns(3)
    cols[0].metric("Erros", n_err)
    cols[1].metric("Avisos", n_warn)
    status = "Reprovado" if n_err else ("Aprovado com ressalvas" if n_warn else "Aprovado")
    cols[2].metric("Resultado", status)

    if not report.findings:
        st.success("Nenhum problema encontrado.")
        return

    rows = [{"Severidade": f.severity, "Check": f.check, "Período": f.period, "Mensagem": f.message}
            for f in report.findings]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def render_analyzer(indices):
    labels = {
        "rentabilidade": "Rentabilidade", "liquidez": "Liquidez",
        "endividamento": "Endividamento", "eficiencia": "Eficiência", "caixa": "Fluxo de caixa",
    }
    for key, title in labels.items():
        st.subheader(title)
        cols = st.columns(3)
        for i, (name, value) in enumerate(indices[key].items()):
            display = "n/d" if isinstance(value, float) and pd.isna(value) else f"{value:,.2f}"
            cols[i % 3].metric(name, display)


def render_dcf(result):
    cols = st.columns(3)
    cols[0].metric("Enterprise value", f"{result.enterprise_value:,.0f}")
    cols[1].metric("Equity value", f"{result.equity_value:,.0f}")
    cols[2].metric("EV/EBITDA implícito", f"{result.implied_ev_ebitda:.1f}x")

    pct_tv = result.pv_terminal_value / result.enterprise_value if result.enterprise_value else float("nan")
    st.caption(f"Terminal value é {pct_tv:.0%} do enterprise value.")

    rows = [{"Período": p.period, "Revenue": p.revenue, "EBITDA": p.ebitda,
             "EBIT": p.ebit, "FCF": p.fcf, "PV(FCF)": p.pv_fcf} for p in result.periods]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.subheader("Sensibilidade")
    st.dataframe(result.sensitivity, use_container_width=True)


def render_wacc(result):
    cols = st.columns(3)
    cols[0].metric("Cost of equity", f"{result.cost_of_equity:.1%}")
    cols[1].metric("Cost of debt (after-tax)", f"{result.cost_of_debt_aftertax:.1%}")
    cols[2].metric("WACC", f"{result.wacc:.2%}")

    if result.beta_was_relevered:
        st.caption(f"Beta desalavancado {result.unlevered_beta:.2f} relevancado para {result.beta:.2f} "
                    f"(Hamada, D/E implícito pela dívida/equity informados).")

    rows = [
        {"Item": "Risk-free rate", "Valor": f"{result.risk_free_rate:.1%}"},
        {"Item": "Equity risk premium", "Valor": f"{result.equity_risk_premium:.1%}"},
        {"Item": "Country risk premium", "Valor": f"{result.country_risk_premium:.1%}"},
        {"Item": "Beta", "Valor": f"{result.beta:.2f}"},
        {"Item": "Peso equity", "Valor": f"{result.weight_equity:.1%}"},
        {"Item": "Peso dívida", "Valor": f"{result.weight_debt:.1%}"},
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def dcf_param_inputs():
    wacc = st.number_input("WACC", min_value=0.0, max_value=1.0, value=0.13, step=0.005, format="%.3f")
    method = st.radio("Valor terminal", ["Gordon growth", "Exit multiple"], horizontal=True)
    terminal_growth = exit_multiple = None
    if method == "Gordon growth":
        terminal_growth = st.number_input("Terminal growth", min_value=0.0, max_value=wacc - 0.001,
                                           value=min(0.04, max(wacc - 0.01, 0.0)), step=0.005, format="%.3f")
    else:
        exit_multiple = st.number_input("Exit multiple (EV/EBITDA)", min_value=0.1, value=7.5, step=0.5)
    net_debt = st.number_input("Dívida líquida", value=1500.0, step=100.0)
    return {
        "wacc": wacc,
        "terminal_method": "gordon" if method == "Gordon growth" else "exit_multiple",
        "terminal_growth": terminal_growth,
        "exit_multiple": exit_multiple,
        "net_debt": net_debt,
    }


def wacc_param_inputs():
    st.caption("Deixe em branco para usar o valor da planilha enviada.")
    overrides = {}
    with st.expander("Sobrescrever premissas (opcional)"):
        crp = st.number_input("Country risk premium (sobrescrever)", value=0.0, step=0.005, format="%.3f")
        if crp:
            overrides["country_risk_premium"] = crp
        beta = st.number_input("Beta levered (sobrescrever)", value=0.0, step=0.05)
        if beta:
            overrides["beta"] = beta
    return {"overrides": overrides}


MODULES = {
    "validator": {
        "label": "Financial-Model-Validator",
        "desc": "Confere se o modelo financeiro fecha: EBITDA bridge, balanço, caixa, impostos.",
        "template_file": "template_validator.xlsx",
        "hint": "Planilha com linhas = itens (Revenue, EBITDA, D&A, EBIT, Taxes...) e colunas = período.",
        "run": adapters.run_validator,
        "render": render_validator,
        "params": None,
    },
    "analyzer": {
        "label": "Financial-Analysis",
        "desc": "Lê a demonstração financeira e calcula os principais índices.",
        "template_file": "template_analyzer.xlsx",
        "hint": "Planilha de duas colunas: rótulo do campo e valor.",
        "run": adapters.run_analyzer,
        "render": render_analyzer,
        "params": None,
    },
    "dcf": {
        "label": "Parametrized-DCF",
        "desc": "Valuation por fluxo de caixa descontado, com sensibilidade de premissas.",
        "template_file": "template_dcf.xlsx",
        "hint": "Planilha com Revenue, EBITDA, D&A, Capex, Change in NWC, Tax Rate por período.",
        "run": adapters.run_dcf,
        "render": render_dcf,
        "params": dcf_param_inputs,
    },
    "wacc": {
        "label": "WACC-Builder",
        "desc": "Calcula o custo de capital (WACC) via CAPM.",
        "template_file": "template_wacc.xlsx",
        "hint": "Planilha de duas colunas: premissa (Risk-Free Rate, Beta...) e valor.",
        "run": adapters.run_wacc,
        "render": render_wacc,
        "params": wacc_param_inputs,
    },
}


# ---------------------------------------------------------------------------
# Navigation state
# ---------------------------------------------------------------------------

st.session_state.setdefault("view", "home")
st.session_state.setdefault("selected", None)
st.session_state.setdefault("report", None)


def go_home():
    st.session_state.view = "home"
    st.session_state.report = None


def render_home():
    st.title("DD Toolkit")
    st.caption("Luca Rivitti — alimentado por lucanap98 no GitHub")
    st.write("")

    keys = list(MODULES.keys())
    cols = st.columns(2)
    for i, key in enumerate(keys):
        m = MODULES[key]
        with cols[i % 2]:
            with st.container(border=True):
                st.subheader(m["label"])
                st.write(m["desc"])
                st.download_button(
                    "Baixar template", data=_template_bytes(m["template_file"]),
                    file_name=m["template_file"], key=f"dl_{key}", use_container_width=True,
                )
                if st.button("Selecionar", key=f"sel_{key}", use_container_width=True):
                    st.session_state.view = "module"
                    st.session_state.selected = key
                    st.rerun()


def render_module(key):
    m = MODULES[key]
    st.button("← Voltar", on_click=go_home)
    st.title(m["label"])
    st.caption(m["hint"])

    params = m["params"]() if m["params"] else {}

    uploaded = st.file_uploader("Envie sua planilha preenchida", type=["xlsx", "xls", "csv"], key=f"up_{key}")

    if st.button("Rodar análise", type="primary", disabled=uploaded is None):
        try:
            result = m["run"](uploaded, **params)
            st.session_state.report = {"key": key, "result": result}
            st.session_state.view = "report"
            st.rerun()
        except Exception as e:
            st.error(f"Erro: {e}")


def render_report():
    rep = st.session_state.report
    key = rep["key"]
    m = MODULES[key]

    st.button("← Voltar", on_click=go_home)
    st.title(f"Relatório — {m['label']}")
    st.caption(datetime.now().strftime("Gerado em %d/%m/%Y %H:%M"))

    m["render"](rep["result"])

    st.divider()
    with st.expander("Enviar por email"):
        if not emailer.is_configured():
            st.info("Email não configurado neste deploy. Defina as credenciais SMTP em "
                     ".streamlit/secrets.toml para habilitar este recurso (ver README).")
        else:
            to = st.text_input("Enviar para", key=f"email_to_{key}")
            if st.button("Enviar", key=f"email_send_{key}") and to:
                try:
                    emailer.send_report(to, f"Relatório — {m['label']}", "Relatório gerado pelo DD Toolkit.")
                    st.success("Enviado.")
                except Exception as e:
                    st.error(f"Falha ao enviar: {e}")


if st.session_state.view == "home":
    render_home()
elif st.session_state.view == "module":
    render_module(st.session_state.selected)
elif st.session_state.view == "report":
    render_report()
