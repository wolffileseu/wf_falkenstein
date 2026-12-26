"""Pictures the author provides: levelshots for the posters, logos of the ET mods for the gallery."""
from mapfmt import ROOT

MODS = {"vanguardmod": "VANGUARDMOD", "etlegacy": "ET: LEGACY", "jaymod": "JAYMOD", "nitmod": "N!TMOD", "noquarter": "NO QUARTER", "silent": "SILENT", "etpro": "ETPRO", "etpub": "ETPUB",
        "etnam": "ETNAM", "etjump": "ETJUMP", "tjmod": "TJMOD", "xmod": "XMOD"}
POSTERS = sorted((p for p in (ROOT / "assets_inbox/posters").glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".tga")), key=lambda p: p.name.lower())
N_POSTERS = max(8, len(POSTERS))          # below eight pictures the rest shows "your map could hang here"
