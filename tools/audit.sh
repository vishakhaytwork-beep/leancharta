#!/usr/bin/env bash
# Nothing assumed: no sorry, no native code in proofs, no new axioms; and every Act has its three theorems.
set -e
cd "$(dirname "$0")/.."
bad=$(grep -rnE '\bsorry\b|native_decide|^axiom |@\[extern|implemented_by' Leancharta Leancharta.lean || true)
[ -z "$bad" ] || { echo "$bad"; exit 1; }
for f in Leancharta/Acts/*.lean; do
  for t in replays traced typesetting_only; do
    grep -q "^theorem $t : .* := by decide +kernel" "$f" || { echo "no theorem $t in $f"; exit 1; }
  done
  a=$(basename "$f" .lean)
  grep -q "^#print axioms $a.replays" Audit.lean || { echo "Audit.lean does not check $a"; exit 1; }
done
grep -q "^theorem all_found : all.all Quotation.found = true := by" Leancharta/Quotations.lean || { echo "no all_found in Quotations.lean"; exit 1; }
[ "$(grep -c '^def q[0-9]* : Quotation' Leancharta/Quotations.lean)" = "$(grep -c '^theorem q[0-9]*_found : q[0-9]*.found = true := by decide +kernel' Leancharta/Quotations.lean)" ] || { echo "a quotation without its theorem"; exit 1; }
out=$(lake env lean Audit.lean)
echo "$out"
extra=$(echo "$out" | tr '\n' ' ' | grep -oE '\[[^]]*\]' | tr -d '[] ' | tr ',' '\n' | sort -u | grep -vE '^(propext|Classical[.]choice|Quot[.]sound)$' | grep -v '^$' || true)
[ -z "$extra" ] || { echo "unexpected axioms: $extra"; exit 1; }
echo "audit passed"
