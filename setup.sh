#!/usr/bin/env bash
# SARD Video Pipeline setup: deps + Arabic fonts + capability audit
set -euo pipefail
cd "$(dirname "$0")"

echo "[setup] python deps…"
pip install -r requirements.txt

echo "[setup] Arabic fonts (captions shaping + SVG titles)…"
mkdir -p ~/.fonts
BASE="https://raw.githubusercontent.com/notofonts/notofonts.github.io/main/fonts"
for f in NotoNaskhArabic-Regular NotoNaskhArabic-Bold NotoSansArabic-Regular NotoSansArabic-Bold; do
  if [ ! -s ~/.fonts/$f.ttf ]; then
    curl -sL --max-time 60 -o ~/.fonts/$f.ttf \
      "$BASE/${f%%-*}/hinted/ttf/$f.ttf" || echo "[setup] font $f failed (non-fatal)"
  fi
done
fc-cache -f ~/.fonts >/dev/null 2>&1 || true

echo "[setup] capability audit:"
python cli.py doctor || true

echo "[setup] done. Try:"
echo "  python cli.py run examples/be_kind_for_no_reason/script.json --out output/be_kind --burn"
