#!/bin/sh
# Arch Linux PKGBUILD launcher: run the installed Python sources with system Python/Qt.
set -eu

APP_DIR="/usr/lib/personal-pdf-suite"
export PYTHONPATH="$APP_DIR${PYTHONPATH:+:$PYTHONPATH}"
exec python -m app.main "$@"
