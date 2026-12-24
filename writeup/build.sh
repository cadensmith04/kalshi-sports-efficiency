#!/bin/sh
# Rebuild writeup.pdf from writeup.md (needs pandoc and Google Chrome)
cd "$(dirname "$0")"
pandoc writeup.md -s --css style.css --embed-resources -o writeup.html
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --disable-gpu --no-pdf-header-footer --print-to-pdf="$PWD/writeup.pdf" "file://$PWD/writeup.html" 2>/dev/null
