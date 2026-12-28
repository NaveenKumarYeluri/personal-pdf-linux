#!/bin/sh
# Wrapper installed at usr/bin/personal-pdf-suite inside the AppImage AppDir.
set -eu

SELF_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
exec "$SELF_DIR/../lib/personal-pdf-suite/personal-pdf-suite" "$@"
