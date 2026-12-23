#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
test -d node_modules || npm ci
p=apps/chrome-extension
mkdir -p "$p/dist"
node_modules/.bin/esbuild "$p"/*.ts --bundle --outdir="$p/dist"
cp "$p"/{manifest.json,panel.html} node_modules/tesseract.js/dist/worker.min.js node_modules/tesseract.js-core/tesseract-core-lstm.wasm.js node_modules/@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz "$p/dist/"
