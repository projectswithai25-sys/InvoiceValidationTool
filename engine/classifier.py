def classify_document(text: str) -> str:
    t = (text or '').lower()
    if any(k in t for k in ['invoice','tax invoice','gst invoice','bill to','invoice no','invoice #']):
        return 'INVOICE'
    if any(k in t for k in ['master services agreement','msa']):
        return 'MSA'
    if any(k in t for k in ['statement of work','sow']):
        return 'SOW'
    if any(k in t for k in ['work order','wo #','wo no']):
        return 'WO'
    if any(k in t for k in ['change order','amendment']):
        return 'CO'
    return 'UNKNOWN'
