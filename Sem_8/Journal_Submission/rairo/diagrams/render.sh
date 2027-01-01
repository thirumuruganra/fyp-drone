# concept.puml -> ../figures/concept.pdf and .png. Needs internet (plantuml.com) and Edge. Run from diagrams/.
# A browser makes the PDF because it keeps PlantUML's text widths; other SVG converters shift the text.
set -e
T=$(cygpath -m "$(mktemp -d)")
python - "$T" <<'P'
import re, sys, requests
r = requests.get("https://www.plantuml.com/plantuml/svg/~h" + open("concept.puml", encoding="utf-8").read().encode().hex(), timeout=25)
r.raise_for_status()
w, h = map(int, re.search(r'viewBox="0 0 (\d+) (\d+)"', r.text).groups())
open(sys.argv[1] + "/c.html", "w", encoding="utf-8").write(
    f"<!doctype html><meta charset=utf-8><style>@page{{size:{w}px {h + 1}px;margin:0}}body{{margin:0}}svg{{display:block}}"
    f"text{{font-family:Verdana,sans-serif}}</style>{r.text}")
P
"/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --headless --disable-gpu --user-data-dir="$T/p" --no-pdf-header-footer --print-to-pdf="$T/c.pdf" "file:///$T/c.html" 2>/dev/null
cp "$T/c.pdf" ../figures/concept.pdf
pdftoppm -r 130 -png -singlefile ../figures/concept.pdf ../figures/concept
