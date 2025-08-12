from rapidfuzz import process, fuzz
from dateutil import parser as dtp

def build_contract_index(contracts, config):
    idx = {"contracts": contracts, "by_sow": {}, "by_wo": {}, "by_po": {}, "names": []}
    for i, c in enumerate(contracts):
        for s in c["ids"]["sow"]: idx["by_sow"].setdefault(s, []).append(i)
        for w in c["ids"]["wo"]:  idx["by_wo"].setdefault(w, []).append(i)
        for p in c["ids"]["po"]:  idx["by_po"].setdefault(p, []).append(i)
        if c.get("customer"): idx["names"].append((c["customer"], i))
    return idx

def _date_in_range(inv_date, start, end):
    try: d = dtp.parse((inv_date or ""), fuzzy=True).date()
    except: return True
    ok_start = True if not start else d >= dtp.parse(start).date()
    ok_end   = True if not end   else d <= dtp.parse(end).date()
    return ok_start and ok_end

def match_invoice_to_contract(inv, idx, config):
    candidates = set()
    for key, map_name in [("sow_id","by_sow"), ("wo_id","by_wo"), ("po_id","by_po")]:
        if inv.get(key):
            for ci in idx[map_name].get(inv[key], []):
                candidates.add(ci)
    if candidates:
        best_ci, best_score = None, -1
        for ci in candidates:
            c = idx["contracts"][ci]
            score = 1.0
            if not _date_in_range(inv.get("invoice_date"), c.get("effective_start"), c.get("effective_end")):
                score -= 0.3
            if score > best_score:
                best_ci, best_score = ci, score
        c = idx["contracts"][best_ci]
        return {"contract_id": c["contract_id"], "index": best_ci, "method": "id_match", "confidence": max(0.0, min(1.0, best_score))}
    if inv.get("customer") and idx["names"]:
        names = [n for (n,i) in idx["names"]]
        match = process.extractOne(inv["customer"], names, scorer=fuzz.WRatio)
        if match:
            name, score, pos = match[0], match[1], match[2]
            ci = idx["names"][pos][1]
            c = idx["contracts"][ci]
            conf = score/100.0
            if not _date_in_range(inv.get("invoice_date"), c.get("effective_start"), c.get("effective_end")):
                conf -= 0.3
            return {"contract_id": c["contract_id"], "index": ci, "method": "fuzzy_name", "confidence": max(0.0, conf)}
    return None
