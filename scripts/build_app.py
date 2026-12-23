"""Bundle the ordered JavaScript modules into a self-contained offline dashboard."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
frontend = ROOT / "src" / "frontend"
core = ROOT / "src" / "core"
manifest = json.loads((ROOT / "src/bundle.json").read_text(encoding="utf-8"))


def bundle(folder):
    return "\n".join((folder / name).read_text(encoding="utf-8") for name in manifest[folder.name])


template = (frontend / "index.template.html").read_text(encoding="utf-8")
replacements = {
    "/*__STYLES__*/": (frontend / "styles.css").read_text(encoding="utf-8"),
    "/*__DATA__*/": "const DATA="
    + (ROOT / "data/processed/index.json").read_text(encoding="utf-8")
    + ";",
    "/*__ENGINE__*/": bundle(core),
    "/*__UI__*/": bundle(frontend),
}
for marker, value in replacements.items():
    if marker not in template:
        raise ValueError(f"Missing template marker: {marker}")
    template = template.replace(marker, value)
output = ROOT / "dist/AEGIS_AI.html"
output.parent.mkdir(exist_ok=True)
output.write_text(template, encoding="utf-8")
print(f"Built {output.relative_to(ROOT)}")
