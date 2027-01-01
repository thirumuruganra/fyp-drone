# concept.puml -> ../figures/concept.pdf and .png. Needs PlantUML on PATH and Edge. Run from diagrams/.
# A browser makes the PDF because it keeps PlantUML's text widths; other SVG converters shift the text.
set -e
T=$(cygpath -m "$(mktemp -d)")
plantuml -tsvg -o "$T" concept.puml
python - "$T" <<'P'
import re, sys
s = open(sys.argv[1] + "/concept.svg", encoding="utf-8").read()
w, h = map(int, re.search(r'viewBox="0 0 (\d+) (\d+)"', s).groups())
open(sys.argv[1] + "/c.html", "w", encoding="utf-8").write(
    f"<!doctype html><meta charset=utf-8><style>@page{{size:{w}px {h + 1}px;margin:0}}body{{margin:0}}svg{{display:block}}</style>{s}")
P
"/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --headless --disable-gpu --user-data-dir="$T/p" --no-pdf-header-footer --print-to-pdf="$T/c.pdf" "file:///$T/c.html" 2>/dev/null
cp "$T/c.pdf" ../figures/concept.pdf
pdftoppm -r 130 -png -singlefile ../figures/concept.pdf ../figures/concept
