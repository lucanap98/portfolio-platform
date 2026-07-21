# DD Toolkit — portfolio-platform

A web wrapper around four standalone due diligence / valuation scripts, so they can be used without touching Python or a terminal: pick a module, download the expected input template, upload your filled spreadsheet, run it, and get a dedicated report page.

This is Track 2, Phase 1 (MVP wrapper) of the [portfolio roadmap](https://github.com/lucanap98) — the platform layer over [`Financial-Model-Validator`](https://github.com/lucanap98/Financial-Model-Validator), [`Financial-Analysis`](https://github.com/lucanap98/Financial-Analysis), [`Parametrized-DCF`](https://github.com/lucanap98/Parametrized-DCF) and [`WACC-Builder`](https://github.com/lucanap98/WACC-Builder).

## How it's built

- `engines/` — vendored, unmodified copies of each tool's core script. The web app never re-implements valuation logic; it only reads/writes files and renders results, so the app and the standalone CLI tools can never disagree.
- `modules/adapters.py` — thin glue that turns an uploaded file into the DataFrame/values each engine already expects, and calls straight into the engine.
- `modules/emailer.py` — optional send-only report delivery over SMTP.
- `app.py` — the Streamlit UI: a module grid, an upload + parameters page per module, and a dedicated report page.
- `templates/` — pre-generated example/template files, served via download buttons. Regenerate with `python build_templates.py` if any engine's sample data changes.

## Running locally

```bash
pip install -r requirements.txt
python build_templates.py   # only needed once, or after changing an engine's sample data
streamlit run app.py
```

## Deploying

Push this repo, then deploy it for free on [Streamlit Community Cloud](https://streamlit.io/cloud) pointing at `app.py`. No backend or server to manage.

### Enabling "send report by email" (optional)

Sending is the only email feature — there's no inbound parsing (deliberate scope decision, see the roadmap). Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` (or set the same names as environment variables / Streamlit Cloud secrets) and fill in your own SMTP credentials:

```
SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM
```

If these aren't set, the app doesn't break — the email section just shows as unavailable. No credential is ever hardcoded or handled by anyone but you.

### Mobile install (PWA)

Deferred to a follow-up pass, once this is deployed on a real HTTPS URL — a PWA manifest needs a live deployment to actually test "add to home screen" behavior, and Streamlit doesn't support it out of the box (it needs a small static-asset workaround). Until then, the app is fully responsive and usable from a phone browser; it just won't have a home-screen icon yet.

## Tested before shipping

Every adapter was run end to end against each engine's real sample data (validator: 5 seeded errors caught; analyzer: a filled example company; DCF: both Gordon growth and exit multiple modes; WACC: default and CLI-style overrides) and the app itself was smoke-tested headlessly with Streamlit's `AppTest` — home page, all four module pages (including the DCF and WACC parameter widgets), and all four report pages all render with zero exceptions.

## Roadmap

- [ ] Module/plugin contract (Track 2, Phase 2) — once one more module ships, generalize `MODULES` into a manifest + adapter interface so adding a repo doesn't touch `app.py`
- [ ] Orchestration across modules for one "deal" (Track 2, Phase 3)
- [ ] PWA manifest once deployed
- [ ] Scenario comparison view (e.g. WACC 12% vs. 13% vs. 14% side by side)
- [ ] GT-branded PDF export of the report page
- [ ] Comps checker as a paid add-on (Track 2, Phase 4)

## About

Built by [Luca Rivitti](https://www.linkedin.com/) — Valuation & Transaction Advisory @ Grant Thornton Brasil.
