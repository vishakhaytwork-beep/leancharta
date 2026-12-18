import Lean
import Leancharta.Kernel.Text
/-!
# Writing texts in Lean files

`words!"..."` turns a string literal into a `Text` while the file is elaborated, so a generated
file reads as the law's own words while the environment holds the number. `Text.toStr` turns a
text back into a string, for `#eval`.
-/

open Lean Elab Term Meta

namespace Charta

/-- The UTF-8 bytes of a string as a `Text`. Folds from the last byte, so the first is lowest. -/
def Text.ofString (s : String) : Text :=
  let bs := s.toUTF8.toList
  ⟨bs.length, bs.reverse.foldl (fun acc b => acc * 256 + b.toNat) 0⟩

/-- The string a text spells, for reading. -/
def Text.toStr (t : Text) : String :=
  let bytes := (digits t.size t.num).map Nat.toUInt8
  (String.fromUTF8? ⟨bytes.toArray⟩).getD "(not UTF-8)"

instance : ToString Text := ⟨Text.toStr⟩

syntax:max "words!" str : term

elab_rules : term
  | `(words! $s:str) => do
    let t := Text.ofString s.getString
    return mkApp2 (mkConst ``Text.mk) (mkNatLit t.size) (mkNatLit t.num)

end Charta
