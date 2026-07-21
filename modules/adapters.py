"""
adapters.py -- thin glue between the four engine scripts (vendored,
unmodified, in engines/) and the Streamlit UI. Each adapter reads an
uploaded file into the shape the engine already expects, and returns a
plain object the UI can render. No valuation logic lives here -- it all
stays in engines/, so the web app and the standalone CLI tools always
agree.
"""

import io
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engines"))

import pandas as pd
import model_validator
import dcf_model
import wacc_builder
import analisador_core


def _read_indexed_df(uploaded_file) -> pd.DataFrame:
    """Read an uploaded file (xlsx/xls/csv) into a DataFrame with the first
    column as the index -- the convention shared by the validator, DCF and
    WACC-Builder input sheets."""
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        df = pd.read_csv(uploaded_file, index_col=0, sep=None, engine="python")
    else:
        df = pd.read_excel(uploaded_file, index_col=0)
    df.index = df.index.astype(str).str.strip()
    return df


def run_validator(uploaded_file, **kwargs):
    df = _read_indexed_df(uploaded_file)
    return model_validator.validate(df)


def run_analyzer(uploaded_file, **kwargs):
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        raw = pd.read_csv(uploaded_file, sep=";", header=None)
    else:
        raw = pd.read_excel(uploaded_file, header=None)
    dados = {}
    for _, linha in raw.iterrows():
        label, valor = linha[0], linha[1]
        if pd.isna(valor) or pd.isna(label):
            continue
        dados[label] = valor
    return analisador_core.calcular_indices(dados)


def run_dcf(uploaded_file, wacc, terminal_method, terminal_growth, exit_multiple, net_debt, **kwargs):
    df = _read_indexed_df(uploaded_file)
    return dcf_model.run_dcf(
        df, wacc=wacc, terminal_method=terminal_method,
        terminal_growth=terminal_growth, exit_multiple=exit_multiple,
        net_debt=net_debt,
    )


def run_wacc(uploaded_file, overrides=None, **kwargs):
    overrides = overrides or {}
    df = pd.read_excel(uploaded_file, index_col=0) if not uploaded_file.name.lower().endswith(".csv") \
        else pd.read_csv(uploaded_file, index_col=0)
    value_col = df.columns[0]
    values = {}
    for name in df.index:
        if name in wacc_builder.ALL_PARAMS:
            v = df.loc[name, value_col]
            values[name] = float(v) if pd.notna(v) else None
    values.setdefault("Country Risk Premium", 0.0)
    if values.get("Country Risk Premium") is None:
        values["Country Risk Premium"] = 0.0

    beta = overrides.get("beta") if overrides.get("beta") is not None else values.get("Beta")
    unlevered_beta = overrides.get("unlevered_beta") if overrides.get("unlevered_beta") is not None else values.get("Unlevered Beta")
    if overrides.get("beta") is not None:
        unlevered_beta = None
    if overrides.get("unlevered_beta") is not None:
        beta = None

    return wacc_builder.compute_wacc(
        risk_free_rate=overrides.get("risk_free_rate") or values["Risk-Free Rate"],
        equity_risk_premium=overrides.get("equity_risk_premium") or values["Equity Risk Premium"],
        cost_of_debt_pretax=overrides.get("cost_of_debt") or values["Cost of Debt"],
        tax_rate=overrides.get("tax_rate") or values["Tax Rate"],
        debt=overrides.get("debt") or values["Debt"],
        equity=overrides.get("equity") or values["Equity"],
        beta=beta,
        unlevered_beta=unlevered_beta,
        country_risk_premium=overrides.get("country_risk_premium") if overrides.get("country_risk_premium") is not None else values["Country Risk Premium"],
    )
