from .patterns import *
from dateutil import parser as dtp

def _parse_money(s):
    if not s: return None
    s = s.replace(",", "").strip()
    try: return float(s)
    except: return None

def _safe_parse_date(s):
    try: return dtp.parse(s, dayfirst=False, fuzzy=True).date().isoformat()
    except: return None

def parse_invoice_fields(text: str, tables, filename: str):
    inv = {"invoice_number":None,"invoice_date":None,"customer":None,"subtotal":None,"tax":None,"total":None,"sow_id":None,"wo_id":None,"po_id":None,"lines":[]}
    m = RE_INVOICE_NO.search(text or "");  inv["invoice_number"] = m.group(2).strip() if m else None
    m = RE_INVOICE_DATE.search(text or ""); inv["invoice_date"] = _safe_parse_date(m.group(2)) if m else None
    m = RE_CUSTOMER.search(text or "");     inv["customer"] = m.group(2).strip() if m else None
    m = RE_SUBTOTAL.search(text or "");     inv["subtotal"] = _parse_money(m.group(2)) if m else None
    m = RE_TAX.search(text or "");          inv["tax"] = _parse_money(m.group(2)) if m else None
    m = RE_TOTAL.search(text or "");        inv["total"] = _parse_money(m.group(2)) if m else None
    m = RE_SOW.search(text or "");          inv["sow_id"] = m.group(2).strip() if m else None
    m = RE_WO.search(text or "");           inv["wo_id"] = m.group(2).strip() if m else None
    m = RE_PO.search(text or "");           inv["po_id"] = m.group(2).strip() if m else None
    return inv

def parse_contract_entities(text: str, tables, filename: str):
    ent = {"contract_id": filename, "customer": None, "effective_start": None, "effective_end": None, "rate_cards": [], "milestones": [], "ids": {"sow":[], "wo":[], "po":[]}}
    for m in RE_SOW.finditer(text or ""): ent["ids"]["sow"].append(m.group(2).strip())
    for m in RE_WO.finditer(text or ""):  ent["ids"]["wo"].append(m.group(2).strip())
    for m in RE_PO.finditer(text or ""):  ent["ids"]["po"].append(m.group(2).strip())
    m = RE_PERIOD.search(text or "")
    if m:
        ent["effective_start"] = _safe_parse_date(m.group("start"))
        ent["effective_end"] = _safe_parse_date(m.group("end"))
    for m in RE_RATE_ROW.finditer(text or ""):
        ent["rate_cards"].append({"designation": m.group("designation").strip(), "currency": (m.group("currency") or "").upper() or None, "rate": _parse_money(m.group("rate"))})
    for m in RE_MILESTONE.finditer(text or ""):
        ent["milestones"].append({"code": (m.group("code") or "").strip() or None, "description": "milestone", "amount": _parse_money(m.group("amount"))})
    return ent
