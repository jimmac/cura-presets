#!/usr/bin/env bash
# Upload a gcode to a Creality K1 over its built-in web API, with the
# Creality thumbnail convention embedded first (original file untouched).
# usage: k1upload.sh HOST FILE
set -eu
HOST="$1"; FILE="$2"
DIR="$(cd "$(dirname "$0")" && pwd)"
TMP="$(mktemp --suffix=.gcode)"
trap 'rm -f "$TMP"' EXIT
python3 "$DIR/k1thumb.py" "$FILE" "$TMP"
curl -s -m 120 -X POST -F "file=@${TMP}" "http://${HOST}/upload/$(basename "${FILE}")"
echo