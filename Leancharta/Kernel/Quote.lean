import Leancharta.Kernel.History
/-!
# Quoting a provision on a day

`Text.occurs t q` asks whether the words `q` stand anywhere in `t`, byte for byte.
`Provision.reads p d q` asks it of provision `p` as it stood at the end of day `d`, after the
amendments made by then. Proving `reads … = true` checks a quotation against the history;
proving it `= false` shows the words were absent.

Only the wording is checked. How a court would read it is another matter.
-/

namespace Charta

def Text.occursFrom (t q : Text) : Nat → Nat → Bool
  | 0, _ => false
  | k + 1, i => t.standsAt i q || t.occursFrom q k (i + 1)

/-- `q` stands somewhere in `t`. -/
def Text.occurs (t q : Text) : Bool := t.occursFrom q (t.size + 1 - q.size) 0

theorem Text.occursFrom_sound {t q : Text} :
    ∀ k i, t.occursFrom q k i = true → ∃ j, (t.bytes.drop j).take q.size = q.bytes
  | 0, _, h => by simp [Text.occursFrom] at h
  | k + 1, i, h => by
    simp only [Text.occursFrom, Bool.or_eq_true] at h
    rcases h with h | h
    · exact ⟨i, Text.standsAt_sound h⟩
    · exact Text.occursFrom_sound k (i + 1) h

/-- When `occurs` says yes, the words really are there, at some place in the text. -/
theorem Text.occurs_sound {t q : Text} (h : t.occurs q = true) : ∃ j, (t.bytes.drop j).take q.size = q.bytes :=
  Text.occursFrom_sound _ _ h

/-- Provision `p`, as it read at the end of day `d`, contains the words `q`. -/
def Provision.reads (p : Provision) (d : Day) (q : Text) : Bool :=
  match p.asOf d with
  | some t => t.occurs q
  | none => false

end Charta

/-! ## Checking a passage against its source

An amending Act or order quotes the words it puts in. A `Quotation` holds those words (in one
or more parts) and the lines of the amending text that hold them; `found` checks, letter for
letter, that each part stands in those lines. Typesetting is set aside on both sides
(`letters`), as quotation marks, dashes and spacing differ between the two prints. -/

namespace Charta

/-- A list of bytes as a text. -/
def Text.ofBytes (bs : List Nat) : Text := ⟨bs.length, pack bs⟩

/-- A text with typesetting set aside: its letters (as lower case), digits and brackets. -/
def Text.squash (t : Text) : Text := Text.ofBytes (letters t)

structure Quotation where
  /-- Where the words were put, such as `"HRA1998 section-2"` -/
  into : String
  /-- The Act or order that put them there, by legislation.gov.uk id -/
  source : String
  /-- The provision of the source its annotation cites -/
  via : String
  parts : List Text
  /-- Lines of the source, as first enacted or made -/
  excerpt : Text

def Quotation.found (q : Quotation) : Bool :=
  let e := q.excerpt.squash
  q.parts.all (fun x => e.occurs x.squash)

end Charta
