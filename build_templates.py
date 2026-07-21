"""
build_templates.py -- generates the four downloadable template/sample
files into templates/, so the app can serve them as static downloads
instead of regenerating them per request.

Run once locally (or after changing an engine's sample data):
    python build_templates.py
"""

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "engines"))

import sample_model
import sample_company
import sample_assumptions
import analisador_core
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

TEMPLATES_DIR = os.path.join(ROOT, "templates")
os.makedirs(TEMPLATES_DIR, exist_ok=True)


def build_analyzer_template(path):
    """Reuses Financial-Analysis' template layout: a blank fill-in sheet,
    distinct from the other three modules (which ship a filled demo model
    that doubles as a structural example)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Dados"
    ws.column_dimensions["A"].width = 35
    ws.column_dimensions["B"].width = 20

    for row, (label, tipo) in enumerate(analisador_core.CAMPOS, start=1):
        a = ws.cell(row=row, column=1, value=label)
        b = ws.cell(row=row, column=2)
        if tipo is None:
            a.font = Font(bold=True, color="FFFFFF")
            a.fill = PatternFill("solid", start_color="2F5496", fgColor="2F5496")
            b.fill = PatternFill("solid", start_color="2F5496", fgColor="2F5496")
        else:
            b.fill = PatternFill("solid", start_color="FFFACD", fgColor="FFFACD")
    wb.save(path)


if __name__ == "__main__":
    sample_model.model.to_excel(os.path.join(TEMPLATES_DIR, "template_validator.xlsx"))
    sample_company.build_sample().to_excel(os.path.join(TEMPLATES_DIR, "template_dcf.xlsx"))
    sample_assumptions.build_sample().to_excel(os.path.join(TEMPLATES_DIR, "template_wacc.xlsx"))
    build_analyzer_template(os.path.join(TEMPLATES_DIR, "template_analyzer.xlsx"))

    print("Templates generated in templates/:")
    for f in sorted(os.listdir(TEMPLATES_DIR)):
        print(" -", f)
