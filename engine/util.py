from pathlib import Path
import json
def ensure_dirs(outputs_dir: Path):
    outputs_dir.mkdir(parents=True, exist_ok=True)
    (outputs_dir / "audit").mkdir(parents=True, exist_ok=True)
def save_audit_json(audit: dict, audit_dir: Path):
    inv_id = audit.get("invoice", {}).get("invoice_number") or "unknown_invoice"
    safe = "".join([c for c in str(inv_id) if c.isalnum() or c in ("-","_")])[:80]
    p = audit_dir / f"{safe}.json"
    p.write_text(json.dumps(audit, indent=2))
