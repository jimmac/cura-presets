#!/usr/bin/env bash
# Upload a gcode file to a Creality K1 over its built-in web API.
# usage: k1upload.sh HOST FILE
set -eu
HOST="$1"; FILE="$2"
curl -s -m 120 -X POST -F "file=@${FILE}" "http://${HOST}/upload/$(basename "${FILE}")"
echo