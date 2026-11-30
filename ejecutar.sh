#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -x haskell/indicadores ]; then
  echo "Compilando el módulo de Haskell..."
  (cd haskell && ghc -O -o indicadores Indicadores.hs)
fi
python3 edualerta.py "$@"
