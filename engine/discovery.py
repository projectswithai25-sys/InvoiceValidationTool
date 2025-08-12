from pathlib import Path
SUPPORTED = {'.pdf','.png','.jpg','.jpeg'}
def discover_files(roots):
    files = []
    for root in roots:
        for p in Path(root).rglob('*'):
            if p.is_file() and p.suffix.lower() in SUPPORTED:
                files.append(p)
    return files
