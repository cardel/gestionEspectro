#!/usr/bin/env bash
# Checks del paso 5 de lean-proof-check. Correr desde esta carpeta después de `lake build`.
set -euo pipefail
permitidos='propext|Classical.choice|Quot.sound'
teoremas=$(grep -c '^#print axioms' scripts/PrintAxioms.lean)

if grep -rn sorry --include='*.lean' . | grep -v '^\./\.lake/' | grep -v '^\./Challenge\.lean:'; then
  echo "sorry fuera de Challenge.lean"; exit 1
fi
if grep -rnE '^\s*(axiom|unsafe)|implemented_by|native_decide' --include='*.lean' . | grep -v '^\./\.lake/'; then
  echo "axiom, unsafe, implemented_by o native_decide en el proyecto"; exit 1
fi
salida=$(lake env lean scripts/PrintAxioms.lean)
echo "$salida"
lineas=$(grep -cE "depends on axioms|does not depend on any axioms" <<<"$salida" || true)
if [ "$lineas" -ne "$teoremas" ]; then
  echo "se esperaban $teoremas teoremas auditados y hay $lineas"; exit 1
fi
otros=$(grep -o '\[.*\]' <<<"$salida" | tr -d '[] ' | tr ',' '\n' | grep -vxE "$permitidos" || true)
if [ -n "$otros" ]; then
  echo "axiomas no permitidos: $otros"; exit 1
fi
echo "auditoria: $teoremas teoremas, solo $permitidos"
