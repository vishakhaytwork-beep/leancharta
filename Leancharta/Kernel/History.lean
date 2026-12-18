import Leancharta.Kernel.Text
/-!
# Provisions and their histories

A provision (a section of an Act, or a part of a Schedule) is its text as enacted, if it existed
then, a list of dated amendments, and the text legislation.gov.uk prints today. `replays` applies
the amendments one after another and checks that the result is today's text. An amendment
applies only if the bytes it would remove are really there, where it points.

A day is written as one number, yyyymmdd (`20040622` for 22 June 2004), so that later days are
larger numbers.
-/

namespace Charta

abbrev Day := Nat

/-- Who made a change, by legislation.gov.uk id where there is one. -/
inductive Maker where
  /-- An Act of a UK legislature, such as `"ukpga/1949/103"` -/
  | act (id : String)
  /-- A statutory instrument: an order made under a power an Act gives, such as `"uksi/2004/1574"` -/
  | instrument (id : String)
  /-- No annotation, and only spacing, quotation marks or punctuation differ: how the text was
  set, not what it says. `Amendment.typographic` checks that claim. -/
  | editorial
  /-- Two official versions differ and no annotation says why. -/
  | unexplained
  deriving Repr, DecidableEq

inductive Change where
  /-- The provision comes into being with these words. -/
  | create (words : Text)
  /-- At byte `pos`, the words `old` give way to `new`. -/
  | splice (pos : Nat) (old new : Text)
  /-- The provision goes. -/
  | omit
  deriving Repr, DecidableEq

structure Amendment where
  maker : Maker
  /-- The provision of the maker that made the change, as the annotation gives it -/
  via : String
  day : Day
  change : Change
  deriving Repr

/-- Apply one change to the text it finds. The outer `none` means it does not fit. -/
def Change.apply : Change → Option Text → Option (Option Text)
  | .create w, none => match w.canon with
    | true => some (some w)
    | false => none
  | .splice i old new, some t => match t.standsAt i old && new.canon with
    | true => some (some (t.splice i old.size new))
    | false => none
  | .omit, some _ => some none
  | _, _ => none

/-- A splice that applies found `old` where it said, and changed nothing but that. -/
theorem Change.apply_splice {i : Nat} {old new t u : Text}
    (h : (Change.splice i old new).apply (some t) = some (some u)) :
    (t.bytes.drop i).take old.size = old.bytes ∧
    u.bytes = t.bytes.take i ++ new.bytes ++ t.bytes.drop (i + old.size) := by
  cases hc : (t.standsAt i old && new.canon) with
  | false => simp [Change.apply, hc] at h
  | true =>
    simp only [Change.apply, hc, Option.some.injEq] at h
    subst h
    simp only [Bool.and_eq_true] at hc
    have fits : i + old.size ≤ t.size := by
      have := hc.1
      simp only [Text.standsAt, Bool.and_eq_true, Nat.ble_eq] at this
      exact this.1
    exact ⟨Text.standsAt_sound hc.1, Text.splice_bytes fits hc.2⟩

structure Provision where
  /-- The Act, by legislation.gov.uk id, such as `"ukpga/1998/42"` -/
  act : String
  /-- The provision's id in that Act, such as `"section-3"` -/
  id : String
  title : String
  enacted : Option Text
  amendments : List Amendment
  today : Option Text

/-- Run amendments in order from the day `d`, each no earlier than the one before. -/
def runFrom : Day → List Amendment → Option Text → Option (Option Text)
  | _, [], t => some t
  | d, a :: rest, t => match Nat.ble d a.day with
    | false => none
    | true => match a.change.apply t with
      | some t' => runFrom a.day rest t'
      | none => none

def sameOpt : Option Text → Option Text → Bool
  | none, none => true
  | some a, some b => a.same b
  | _, _ => false

theorem sameOpt_eq {a b : Option Text} (h : sameOpt a b = true) : a = b := by
  cases a with
  | none => cases b with
    | none => rfl
    | some _ => simp [sameOpt] at h
  | some x => cases b with
    | none => simp [sameOpt] at h
    | some y =>
      simp only [sameOpt] at h
      rw [Text.same_eq h]

namespace Provision

/-- The text as enacted, with every amendment applied in order, is the text printed today. -/
def replays (p : Provision) : Bool :=
  match runFrom 0 p.amendments p.enacted with
  | some t => sameOpt t p.today
  | none => false

theorem replays_sound {p : Provision} (h : p.replays = true) :
    runFrom 0 p.amendments p.enacted = some p.today := by
  unfold replays at h
  split at h
  · rename_i t ht
    rw [ht, sameOpt_eq h]
  · cases h

/-- The amendments made by the end of day `d`. -/
def madeBy (p : Provision) (d : Day) : List Amendment := p.amendments.filter (fun a => Nat.ble a.day d)

/-- The provision's words at the end of day `d`; `none` if it did not exist then. -/
def asOf (p : Provision) (d : Day) : Option Text :=
  match runFrom 0 (p.madeBy d) p.enacted with
  | some t => t
  | none => none

/-- After its last amendment, a provision that replays reads as it does today. -/
theorem asOf_after_last {p : Provision} {d : Day} (h : p.replays = true) (hd : ∀ a ∈ p.amendments, a.day ≤ d) :
    p.asOf d = p.today := by
  have all : p.madeBy d = p.amendments := by
    unfold madeBy
    rw [List.filter_eq_self]
    intro a ha
    simpa using hd a ha
  unfold asOf
  rw [all, replays_sound h]

end Provision

/-! ## Where each byte came from

A `Piece` is a run of bytes in today's text and where it was written: source `0` is the text as
enacted, source `k + 1` the new words of the `k`-th amendment (counting from 0). Tracking pieces
through the amendments and then reading each from its source must rebuild today's text. -/

structure Piece where
  src : Nat
  start : Nat
  len : Nat
  deriving Repr, DecidableEq

/-- Split pieces at byte `n`: those before it, and those from it on. -/
def cut : Nat → List Piece → List Piece × List Piece
  | _, [] => ([], [])
  | n, p :: ps => match Nat.ble p.len n with
    | true => let r := cut (n - p.len) ps; (p :: r.1, r.2)
    | false => match n with
      | 0 => ([], p :: ps)
      | n + 1 => ([⟨p.src, p.start, n + 1⟩], ⟨p.src, p.start + (n + 1), p.len - (n + 1)⟩ :: ps)

def track : Nat → List Amendment → List Piece → List Piece
  | _, [], ps => ps
  | k, a :: rest, ps => match a.change with
    | .create w => track (k + 1) rest [⟨k, 0, w.size⟩]
    | .omit => track (k + 1) rest []
    | .splice i old new =>
      let front := (cut i ps).1
      let after := (cut old.size (cut i ps).2).2
      let mid := match new.size with
        | 0 => []
        | n + 1 => [⟨k, 0, n + 1⟩]
      track (k + 1) rest (front ++ mid ++ after)

def Amendment.words (a : Amendment) : Text :=
  match a.change with
  | .create w => w
  | .splice _ _ w => w
  | .omit => Text.empty

def wordsOf : List Amendment → Nat → Text
  | [], _ => Text.empty
  | a :: _, 0 => a.words
  | _ :: rest, k + 1 => wordsOf rest k

/-- Lay texts end to end. -/
def join : List Text → Text
  | [] => Text.empty
  | t :: ts => let r := join ts; ⟨t.size + r.size, t.num + 256 ^ t.size * r.num⟩

namespace Provision

def pieces (p : Provision) : List Piece :=
  track 1 p.amendments (match p.enacted with | some t => [⟨0, 0, t.size⟩] | none => [])

def read (p : Provision) (c : Piece) : Text :=
  match c.src with
  | 0 => (p.enacted.getD Text.empty).slice c.start c.len
  | k + 1 => (wordsOf p.amendments k).slice c.start c.len

/-- Every byte printed today is traced to the enactment or to a dated amendment. -/
def traced (p : Provision) : Bool := (join (p.pieces.map p.read)).same (p.today.getD Text.empty)

end Provision

/-! ## Typesetting -/

/-- What is left of a byte when typesetting is set aside: letters (as lower case), digits and
brackets are kept, the rest dropped. -/
def keep (b : Nat) : List Nat :=
  match Nat.ble 97 b && Nat.ble b 122, Nat.ble 65 b && Nat.ble b 90, Nat.ble 48 b && Nat.ble b 57 with
  | true, _, _ => [b]
  | _, true, _ => [b + 32]
  | _, _, true => [b]
  | _, _, _ => match Nat.beq b 40 || Nat.beq b 41 with
    | true => [b]
    | false => []

def letters (t : Text) : List Nat := (t.bytes.map keep).flatten

def sameList : List Nat → List Nat → Bool
  | [], [] => true
  | a :: as, b :: bs => Nat.beq a b && sameList as bs
  | _, _ => false

/-- An amendment called editorial changes no letter, digit or bracket. Any other passes. -/
def Amendment.typographic (a : Amendment) : Bool :=
  match a.maker, a.change with
  | .editorial, .splice _ old new => sameList (letters old) (letters new)
  | .editorial, _ => false
  | _, _ => true

end Charta
