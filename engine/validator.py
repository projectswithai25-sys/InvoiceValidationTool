def validate_invoice_against_contract(inv, match, config):
    reasons, checks = [], {}
    for f in config["validation"]["required_invoice_fields"]:
        if not inv.get(f):
            reasons.append(f"Missing required field: {f}")
    checks["required_fields_ok"] = (len(reasons)==0)

    subtotal = inv.get("subtotal")
    tax = inv.get("tax") or 0.0
    total = inv.get("total")
    if subtotal is not None and total is not None:
        expected = (subtotal or 0) + (tax or 0)
        tol = config["validation"]["allow_rounding_diff"]
        if abs(expected - total) > tol:
            reasons.append(f"Math mismatch: subtotal+tax={expected} vs total={total} (tol={tol})")
            checks["arithmetic_ok"] = False
        else:
            checks["arithmetic_ok"] = True
    else:
        checks["arithmetic_ok"] = True

    if inv.get("sow_id") and match.get("method") != "id_match":
        reasons.append("SOW present on invoice but match was not via ID (review)")
    if inv.get("wo_id") and match.get("method") != "id_match":
        reasons.append("WO present on invoice but match was not via ID (review)")
    checks["contract_match_method"] = match.get("method")

    status = "Pass" if (checks["required_fields_ok"] and checks["arithmetic_ok"] and len(reasons)==0) else "Needs Review"
    return {"status": status, "reasons": reasons, "checks": checks}
