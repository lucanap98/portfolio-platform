"""
analisador_core.py -- return-based ratio calculations, adapted from
Financial-Analysis/analisador.py (which is an interactive CLI that prints
results). Same fields, same formulas -- packaged here as a function that
returns a dict so it can be reused by both the CLI and the web app.
"""

import math
import pandas as pd

CAMPOS = [
    ("IDENTIFICAÇÃO", None),
    ("Nome da Empresa", "texto"),
    ("Período (ex: 2024)", "texto"),
    ("DRE", None),
    ("Receita Líquida", "numero"),
    ("Custo dos Produtos Vendidos", "numero"),
    ("Lucro Bruto", "numero"),
    ("Despesas Operacionais", "numero"),
    ("EBIT", "numero"),
    ("Depreciação e Amortização", "numero"),
    ("Despesas Financeiras", "numero"),
    ("Lucro Líquido", "numero"),
    ("BALANÇO — ATIVO", None),
    ("Caixa e Equivalentes", "numero"),
    ("Contas a Receber", "numero"),
    ("Estoques", "numero"),
    ("Ativo Circulante", "numero"),
    ("Ativo Total", "numero"),
    ("BALANÇO — PASSIVO E PL", None),
    ("Fornecedores", "numero"),
    ("Passivo Circulante", "numero"),
    ("Dívida Curto Prazo", "numero"),
    ("Dívida Longo Prazo", "numero"),
    ("Patrimônio Líquido", "numero"),
    ("FLUXO DE CAIXA", None),
    ("Fluxo de Caixa Operacional", "numero"),
    ("CapEx", "numero"),
]


def safe_div(numerador, denominador):
    try:
        if denominador == 0 or pd.isna(denominador) or pd.isna(numerador):
            return float("nan")
        return numerador / denominador
    except TypeError:
        return float("nan")


def load_dados(path: str) -> dict:
    """Load the two-column template (label in col A, value in col B)."""
    if path.lower().endswith(".csv"):
        df = pd.read_csv(path, sep=";", header=None)
    else:
        df = pd.read_excel(path, header=None)
    dados = {}
    for _, linha in df.iterrows():
        label, valor = linha[0], linha[1]
        if pd.isna(valor) or pd.isna(label):
            continue
        dados[label] = valor
    return dados


def calcular_indices(dados: dict) -> dict:
    """Same formulas as analisador.calcular_indices, returned as a dict
    instead of printed."""
    g = dados.get

    margem_bruta = safe_div(g("Lucro Bruto"), g("Receita Líquida"))
    margem_liquida = safe_div(g("Lucro Líquido"), g("Receita Líquida"))
    margem_ebit = safe_div(g("EBIT"), g("Receita Líquida"))
    ebitda = (g("EBIT") or 0) + (g("Depreciação e Amortização") or 0)
    margem_ebitda = safe_div(ebitda, g("Receita Líquida"))
    roa = safe_div(g("Lucro Líquido"), g("Ativo Total"))
    roe = safe_div(g("Lucro Líquido"), g("Patrimônio Líquido"))

    liquidez_corrente = safe_div(g("Ativo Circulante"), g("Passivo Circulante"))
    liquidez_seca = safe_div((g("Ativo Circulante") or 0) - (g("Estoques") or 0), g("Passivo Circulante"))
    liquidez_imediata = safe_div(g("Caixa e Equivalentes"), g("Passivo Circulante"))

    divida_total = (g("Dívida Curto Prazo") or 0) + (g("Dívida Longo Prazo") or 0)
    divida_liquida = divida_total - (g("Caixa e Equivalentes") or 0)
    de_ratio = safe_div(divida_total, g("Patrimônio Líquido"))
    cobertura_juros = safe_div(g("EBIT"), g("Despesas Financeiras"))
    divida_ebitda = safe_div(divida_liquida, ebitda)

    pmr = safe_div((g("Contas a Receber") or 0) * 360, g("Receita Líquida"))
    pme = safe_div((g("Estoques") or 0) * 360, g("Custo dos Produtos Vendidos"))
    pmp = safe_div((g("Fornecedores") or 0) * 360, g("Custo dos Produtos Vendidos"))
    ciclo_financeiro = pmr + pme - pmp

    fcl = (g("Fluxo de Caixa Operacional") or 0) - (g("CapEx") or 0)
    qualidade_lucro = safe_div(g("Fluxo de Caixa Operacional"), g("Lucro Líquido"))

    return {
        "rentabilidade": {
            "Margem Bruta": margem_bruta, "Margem EBIT": margem_ebit,
            "Margem EBITDA": margem_ebitda, "Margem Líquida": margem_liquida,
            "ROA": roa, "ROE": roe,
        },
        "liquidez": {
            "Liquidez Corrente": liquidez_corrente, "Liquidez Seca": liquidez_seca,
            "Liquidez Imediata": liquidez_imediata,
        },
        "endividamento": {
            "Dívida / PL": de_ratio, "Cobertura de Juros": cobertura_juros,
            "Dívida Líq. / EBITDA": divida_ebitda,
        },
        "eficiencia": {
            "PMR (recebimento)": pmr, "PME (estoque)": pme,
            "PMP (pagamento)": pmp, "Ciclo Financeiro": ciclo_financeiro,
        },
        "caixa": {
            "FCL (Caixa Livre)": fcl, "Qualidade do Lucro": qualidade_lucro,
        },
    }
