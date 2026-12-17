#!/usr/bin/env bash
# Sonivox installer (Linux/macOS): uv + Python 3.12, both repos side by side
# in ~/Projects, voice extra only (Word/PowerPoint/PDF COM extras are
# Windows-only; their pywin32 dependency is skipped by platform marker),
# Vosk model, tests. Idempotent: existing clones are fast-forward pulled,
# an existing model is kept. Does not install any document apps.
#
# Usage:
#   ./install.sh [INSTALL_DIR]     (default: ~/Projects)
#   DRY_RUN=1 ./install.sh         (print steps, change nothing)
#   SKIP_MODEL=1 ./install.sh      (skip model download)
#   SKIP_TESTS=1 ./install.sh      (skip test run)
set -euo pipefail

INSTALL_DIR="${1:-$HOME/Projects}"
DRY_RUN="${DRY_RUN:-0}"
SKIP_MODEL="${SKIP_MODEL:-0}"
SKIP_TESTS="${SKIP_TESTS:-0}"

CORE_REPO="https://github.com/Vinoth577/sonivox.git"
PLUGINS_REPO="https://github.com/Vinoth577/sonivox-plugins.git"
MODEL_URL="https://alphacephei.com/vosk/models/vosk-model-small-en-in-0.4.zip"
MODEL_DIR_NAME="vosk-model-small-en-in-0.4"

step() { printf '\n==> %s\n' "$*"; }
run() {
    if [ "$DRY_RUN" = "1" ]; then
        printf '[dry-run] %s\n' "$*"
    else
        "$@"
    fi
}
have() { command -v "$1" >/dev/null 2>&1; }

# --- uv ----------------------------------------------------------------------
step "Checking uv"
if [ -x "$HOME/.local/bin/uv" ]; then
    export PATH="$HOME/.local/bin:$PATH"
fi
if ! have uv; then
    run curl -LsSf https://astral.sh/uv/install.sh
    if [ "$DRY_RUN" != "1" ]; then
        export PATH="$HOME/.local/bin:$PATH"
    fi
    if ! have uv && [ "$DRY_RUN" != "1" ]; then
        echo "uv is still not on PATH. Open a new shell and re-run this script." >&2
        exit 1
    fi
fi
run uv python install 3.12

if ! have git; then
    echo "git is required but was not found on PATH. Install git and re-run." >&2
    exit 1
fi

# --- Repos side by side ------------------------------------------------------
clone_or_pull() {
    name="$1"; url="$2"; dest="$3"
    if [ -d "$dest/.git" ]; then
        run git -C "$dest" pull --ff-only origin main
    elif [ -e "$dest" ] && [ -n "$(ls -A "$dest" 2>/dev/null)" ]; then
        echo "$dest exists, is not empty, and is not a git clone. Move it aside and re-run." >&2
        exit 1
    else
        run git clone "$url" "$dest"
    fi
}

step "Cloning/pulling repos into $INSTALL_DIR"
CORE_PATH="$INSTALL_DIR/sonivox"
PLUGINS_PATH="$INSTALL_DIR/sonivox-plugins"
clone_or_pull sonivox "$CORE_REPO" "$CORE_PATH"
clone_or_pull sonivox-plugins "$PLUGINS_REPO" "$PLUGINS_PATH"

# --- Python environment (voice only on Linux/macOS) --------------------------
step "Installing core environment (voice extra)"
run sh -c "cd '$CORE_PATH' && uv sync --extra voice"

# --- System-wide `sonivox` command -------------------------------------------
step "Installing 'sonivox' command ($HOME/.local/bin)"
BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
if [ "$DRY_RUN" = "1" ]; then
    printf '[dry-run] write %s/sonivox wrapper and add to PATH in ~/.bashrc/~/.zshrc\n' "$BIN_DIR"
else
    mkdir -p "$BIN_DIR"
    {
        printf '%s\n' '#!/bin/sh'
        printf 'exec uv run --extra voice --extra word --extra powerpoint --extra pdf --project "%s" sonivox "$@"\n' "$CORE_PATH"
    } > "$BIN_DIR/sonivox"
    chmod +x "$BIN_DIR/sonivox"
    case ":$PATH:" in
        *":$BIN_DIR:"*) ;;
        *) export PATH="$BIN_DIR:$PATH" ;;
    esac
    for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
        if [ -f "$rc" ] && ! grep -q '# sonivox' "$rc" 2>/dev/null; then
            printf '\n# sonivox\nexport PATH="%s:$PATH"\n' "$BIN_DIR" >> "$rc"
        fi
    done
fi

# --- Vosk model --------------------------------------------------------------
step "Vosk model"
MODEL_FINAL="$CORE_PATH/models/$MODEL_DIR_NAME/am/final.mdl"
if [ "$SKIP_MODEL" = "1" ]; then
    echo "Skipped (SKIP_MODEL=1). Voice mode needs the model at models/$MODEL_DIR_NAME"
elif [ -f "$MODEL_FINAL" ]; then
    echo "Model already present: $MODEL_FINAL"
else
    run mkdir -p "$CORE_PATH/models"
    TMP_ZIP="$(mktemp)"
    run curl -fL "$MODEL_URL" -o "$TMP_ZIP"
    # python3 -m zipfile avoids depending on unzip being installed.
    run python3 -m zipfile -e "$TMP_ZIP" "$CORE_PATH/models"
    run rm -f "$TMP_ZIP"
    if [ "$DRY_RUN" != "1" ] && [ ! -f "$MODEL_FINAL" ]; then
        echo "Model extraction did not produce $MODEL_FINAL" >&2
        exit 1
    fi
fi

# --- Tests -------------------------------------------------------------------
if [ "$SKIP_TESTS" != "1" ]; then
    step "Running core tests"
    run sh -c "cd '$CORE_PATH' && uv run python -m unittest discover -s test"
fi

step "Done"
echo "Open your document/PDF app (e.g. LibreOffice, a browser PDF viewer), then open a new terminal and run:  sonivox --listen"
echo "(works from any folder; inside the repo the equivalent is: uv run sonivox --listen)"
echo "On Windows the same flow targets Word/PowerPoint/SumatraPDF via install.ps1."
