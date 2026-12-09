#!/usr/bin/env bash

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    echo "Ejecuta: source ./setup.sh" >&2
    exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if command -v pixi >/dev/null 2>&1; then
    _pixi_bin="$(command -v pixi)"
elif [[ -x "$HOME/.pixi/bin/pixi" ]]; then
    _pixi_bin="$HOME/.pixi/bin/pixi"
else
    _pixi_bin=""
fi

if [[ -n "$_pixi_bin" ]]; then
    (cd "$SCRIPT_DIR" && "$_pixi_bin" install)
    pushd "$SCRIPT_DIR" >/dev/null
    eval "$("$_pixi_bin" shell-hook)"
    popd >/dev/null
    _mojo_bin="$(command -v mojo || true)"
    if [[ -z "$_mojo_bin" ]]; then
        echo "Pixi activó el entorno, pero no se encontró el ejecutable Mojo." >&2
        return 1
    fi
elif [[ -n "${MOJO_BIN:-}" && -x "$MOJO_BIN" ]]; then
    _mojo_bin="$MOJO_BIN"
elif command -v mojo >/dev/null 2>&1; then
    _mojo_bin="$(command -v mojo)"
elif [[ -x "$HOME/.modular/pkg/packages.modular.com_mojo/bin/mojo" ]]; then
    _mojo_bin="$HOME/.modular/pkg/packages.modular.com_mojo/bin/mojo"
else
    echo "No se encontró Mojo ni Pixi. Activa Mojo en WSL o define MOJO_BIN." >&2
    return 1
fi

export MOJO_BIN="$_mojo_bin"
export PATH="$(dirname "$MOJO_BIN"):$PATH"
echo "Entorno Mojo activo: $MOJO_BIN"
unset _mojo_bin
