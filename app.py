import os, sys
# Ensure local 'engine' package is importable
APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import streamlit as st
import pandas as pd
import yaml
import tempfile
from pathlib import Path
import zipfile
import io

from engine.discovery import discover_files
from engine.extractors import extract_text_structured
from engine.classifier import classify_document
from engine.parsers import parse_invoice_fields, parse_contract_entities
from engine.matcher import build_contract_index, match_invoice_to_contract
from engine.validator import validate_invoice_against_contract
from engine.util import ensure_dirs, save_audit_json

st.set_page_config(page_title="Invoice ↔ Contract Validator (Online)", layout="wide")
st.title("🌐 Invoice ↔ Contract Validator — Online")
st.caption("Upload PDFs / Images (or a .zip). All processing stays in this app instance.")

CFG_PATH = Path("config.yaml")
if not CFG_PATH.exists():
    st.error("config.yaml not found in app root.")
    st.stop()
config = yaml.safe_load(CFG_PATH.read_text())

uploaded_zip = st.file_uploader("Upload a ZIP with PDFs/JPGs/PNGs (recommended)", type=["zip"], accept_multiple_files=False)
uploaded_files = st.file_uploader("…or upload individual files", type=["pdf","png","jpg","jpeg"], accept_multiple_files=True)

if st.button("🚀 Process"):
    if not uploaded_zip and not uploaded_files:
        st.warning("Please upload a ZIP or some files.")
        st.stop()

    workdir = Path(tempfile.mkdtemp(prefix="icv_online_"))
    inputs_dir = workdir / "inputs"
    outputs_dir = workdir / "outputs"
    inputs_dir.mkdir(parents=True, exist_ok=True)
    ensure_dirs(outputs_dir)

    if uploaded_zip:
        zbytes = uploaded_zip.read()
        with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
            zf.extractall(inputs_dir)
    if uploaded_files:
        for f in uploaded_files:
            p = inputs_dir / f.name
            with open(p, "wb") as out:
                out.write(f.read())

    st.write("Scanning files…")
    files = discover_files([inputs_dir])
    st.write(f"Found {len(files)} documents.")

    docs = []
    prog = st.progress(0)
    for i, f in enumerate(files, start=1):
        try:
            text, tables = extract_text_structured(f, config)
            doc_type = classify_document(text)
            docs.append({"path": str(f), "type": doc_type, "text": text, "tables": tables})
        except Exception as e:
            st.warning(f"Failed to extract {f.name}: {e}")
        prog.progress(min(i/len(files), 1.0))

    contracts_raw = [d for d in docs if d["type"] in ("MSA","SOW","WO","CO")]
    invoices_raw = [d for d in docs if d["type"] == "INVOICE"]
    st.write(f"Contracts: {len(contracts_raw)} | Invoices: {len(invoices_raw)}")

    # Parse contracts
    contract_entities = []
    for d in contracts_raw:
        try:
            ents = parse_contract_entities(d["text"], d["tables"], Path(d["path"]).name)
            ents["doc_type"] = d["type"]
            ents["path"] = d["path"]
            contract_entities.append(ents)
        except Exception as e:
            st.warning(f"Contract parse failed for {d['path']}: {e}")

    idx = build_contract_index(contract_entities, config)

    # Parse invoices, match, validate
    results = []
    for d in invoices_raw:
        inv = parse_invoice_fields(d["text"], d["tables"], Path(d["path"]).name)
        match = match_invoice_to_contract(inv, idx, config)
        if match and match.get("confidence",0) >= config["matching"]["min_confidence_pass"]:
            validation = validate_invoice_against_contract(inv, match, config)
        else:
            validation = {"status":"Needs Review",
                          "reasons":[f"No high-confidence contract match (score={match.get('confidence',0):.2f})"] if match else ["No contract match"],
                          "checks":{}}
        audit = {"invoice": inv, "match": match, "validation": validation, "source_path": d["path"]}
        save_audit_json(audit, outputs_dir / "audit")
        results.append({
            "invoice_id": inv.get("invoice_number"),
            "invoice_date": inv.get("invoice_date"),
            "customer": inv.get("customer"),
            "total": inv.get("total"),
            "match_contract_id": match.get("contract_id") if match else None,
            "confidence": match.get("confidence") if match else 0,
            "status": validation.get("status"),
            "reasons": "; ".join(validation.get("reasons", []))
        })

    if not results:
        st.info("No invoices detected. Check your uploads or patterns.")
    else:
        df = pd.DataFrame(results).sort_values(by=["status","confidence"], ascending=[True, False])
        st.dataframe(df, use_container_width=True)
        st.download_button("⬇️ Download summary.csv", data=df.to_csv(index=False).encode("utf-8"),
                           file_name="summary.csv", mime="text/csv")

st.caption("Tip: keep the repo structure flat — app.py and engine/ at repo root.")
