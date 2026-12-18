#!/usr/bin/env bash
# Reúne en una carpeta la página de web/, el modelo de solver/ y MiniZinc para navegador.
# Uso: scripts/armar-pagina.sh [destino]   (por defecto build/pagina)
set -euo pipefail
cd "$(dirname "$0")/.."
destino="${1:-build/pagina}"
version=4.6.1
suma=f36594324435ebc8233a42a98699276e15660292b47818d96cacbca806c97bcc401c465019bf7ec7bf428caeb536d8a44332ccbfba5c866fc344951a5542cd0d
paquete="build/minizinc-$version.tgz"
mkdir -p build "$destino/solver/data" "$destino/minizinc"
[ -f "$paquete" ] || curl -fsSL -o "$paquete" "https://registry.npmjs.org/minizinc/-/minizinc-$version.tgz"
echo "$suma  $paquete" | sha512sum --check --quiet
tar -xzf "$paquete" -C "$destino/minizinc" --strip-components=2 \
  package/dist/minizinc.mjs package/dist/minizinc-worker.js package/dist/minizinc.wasm package/dist/minizinc.data
tar -xzf "$paquete" -C "$destino/minizinc" --strip-components=1 package/LICENSE
cp web/*.{html,css,js} "$destino/"
cp solver/{optimizar,asignacion}.mzn "$destino/solver/"
cp solver/data/*.dzn "$destino/solver/data/"
