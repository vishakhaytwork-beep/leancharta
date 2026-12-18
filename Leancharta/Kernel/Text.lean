/-!
# Text as a number

The kernel has to replay thousands of edits on texts thousands of bytes long. A list of
characters would make that slow: every step is a constructor. Natural numbers are fast: the
kernel does arithmetic on them natively, at any size. So a `Text` here is its length in bytes
and one natural number, whose base-256 digits, lowest first, are the text's UTF-8 bytes.

Reading part of a text, checking that some words stand at a place, or putting new words in
place of old ones, is then a few divisions, remainders and multiplications. The theorems in
this file show that those sums do to the list of bytes exactly what they claim to.

Core Lean only: no Mathlib, and no axioms beyond the standard ones.
-/

namespace Charta

/-! ## Bytes and numbers -/

/-- A list of bytes as a number, the first byte as the lowest digit. -/
def pack : List Nat → Nat
  | [] => 0
  | b :: bs => b + 256 * pack bs

/-- The lowest `k` base-256 digits of `n`, lowest first. -/
def digits : Nat → Nat → List Nat
  | 0, _ => []
  | k + 1, n => n % 256 :: digits k (n / 256)

@[simp] theorem digits_zero (n : Nat) : digits 0 n = [] := rfl

@[simp] theorem digits_succ (k n : Nat) : digits (k + 1) n = n % 256 :: digits k (n / 256) := rfl

@[simp] theorem length_digits : ∀ k n, (digits k n).length = k
  | 0, _ => rfl
  | k + 1, n => by simp [length_digits k]

/-- Writing bytes as a number and reading them back gives the same bytes. -/
theorem digits_pack : ∀ bs : List Nat, (∀ b ∈ bs, b < 256) → digits bs.length (pack bs) = bs
  | [], _ => rfl
  | b :: bs, h => by
    have hb : b < 256 := h b (by simp)
    have rest := digits_pack bs (fun x hx => h x (by simp [hx]))
    have lo : (b + 256 * pack bs) % 256 = b := by
      rw [Nat.add_mul_mod_self_left]; exact Nat.mod_eq_of_lt hb
    have hi : (b + 256 * pack bs) / 256 = pack bs := by
      rw [Nat.add_mul_div_left _ _ (by decide), Nat.div_eq_of_lt hb, Nat.zero_add]
    simp only [List.length_cons, pack, digits_succ, lo, hi, rest]

/-- The digits of a number split where you like: the low `m`, then the next `n`. -/
theorem digits_add : ∀ m n c, digits (m + n) c = digits m c ++ digits n (c / 256 ^ m)
  | 0, n, c => by simp
  | m + 1, n, c => by
    rw [show m + 1 + n = (m + n) + 1 by omega, digits_succ, digits_succ, List.cons_append,
      digits_add m n (c / 256), Nat.div_div_eq_div_mul, Nat.pow_succ, Nat.mul_comm 256]

/-- What lies above the `k`-th digit does not change the low `k` digits. -/
theorem digits_high : ∀ k c d, digits k (c + 256 ^ k * d) = digits k c
  | 0, _, _ => rfl
  | k + 1, c, d => by
    have e : c + 256 ^ (k + 1) * d = c + 256 * (256 ^ k * d) := by
      rw [Nat.pow_succ, Nat.mul_comm (256 ^ k) 256, Nat.mul_assoc]
    rw [e, digits_succ, digits_succ, Nat.add_mul_mod_self_left, Nat.add_mul_div_left _ _ (by decide),
      digits_high k]

theorem digits_mod (k c : Nat) : digits k (c % 256 ^ k) = digits k c := by
  conv => rhs; rw [← Nat.mod_add_div c (256 ^ k)]
  rw [digits_high]

/-! ## Texts -/

/-- A text: how many bytes it has, and the number they spell. -/
structure Text where
  size : Nat
  num : Nat
  deriving DecidableEq, Repr

namespace Text

def bytes (t : Text) : List Nat := digits t.size t.num

/-- No digits beyond the stated size, so that one list of bytes has one number. -/
def canon (t : Text) : Bool := Nat.blt t.num (256 ^ t.size)

def empty : Text := ⟨0, 0⟩

/-- `n` bytes of `t`, starting at byte `i`. -/
def slice (t : Text) (i n : Nat) : Text := ⟨n, t.num / 256 ^ i % 256 ^ n⟩

/-- `t` with the `n` bytes at `i` taken out and `u` put in their place. -/
def splice (t : Text) (i n : Nat) (u : Text) : Text :=
  ⟨i + u.size + (t.size - (i + n)),
   t.num % 256 ^ i + 256 ^ i * u.num + 256 ^ (i + u.size) * (t.num / 256 ^ (i + n))⟩

/-- The words `q` stand in `t` at byte `i`: a bound check, a division and a comparison. -/
def standsAt (t : Text) (i : Nat) (q : Text) : Bool :=
  Nat.ble (i + q.size) t.size && Nat.beq (t.num / 256 ^ i % 256 ^ q.size) q.num

/-- Two texts are the same: same size, same number. -/
def same (a b : Text) : Bool := Nat.beq a.size b.size && Nat.beq a.num b.num

theorem same_eq {a b : Text} (h : a.same b = true) : a = b := by
  simp only [same, Bool.and_eq_true] at h
  cases a; cases b; simp_all

/-- Reading a slice is taking bytes from the list. -/
theorem slice_bytes {t : Text} {i n : Nat} (h : i + n ≤ t.size) :
    (t.slice i n).bytes = (t.bytes.drop i).take n := by
  obtain ⟨k, hk⟩ : ∃ k, t.size = i + (n + k) := ⟨t.size - (i + n), by omega⟩
  simp only [bytes, slice, digits_mod, hk, digits_add]
  rw [List.drop_left' (by simp), List.take_left' (by simp)]

/-- **Splicing numbers is editing text.** The bytes before `i` and after the cut are untouched,
and the bytes of `u` stand between them. -/
theorem splice_bytes {t u : Text} {i n : Nat} (h : i + n ≤ t.size) (hu : u.canon = true) :
    (t.splice i n u).bytes = t.bytes.take i ++ u.bytes ++ t.bytes.drop (i + n) := by
  have hu' : u.num < 256 ^ u.size := by simpa [canon] using hu
  obtain ⟨k, hk⟩ : ∃ k, t.size = (i + n) + k := ⟨t.size - (i + n), by omega⟩
  have hsize : t.size - (i + n) = k := by omega
  have hpi : 0 < 256 ^ i := Nat.pow_pos (by decide)
  have hpu : 0 < 256 ^ u.size := Nat.pow_pos (by decide)
  -- the number, regrouped: low part, then u, then the rest of t, each above the last
  let r := t.num / 256 ^ (i + n)
  have regroup : t.num % 256 ^ i + 256 ^ i * u.num + 256 ^ (i + u.size) * r
      = t.num % 256 ^ i + 256 ^ i * (u.num + 256 ^ u.size * r) := by
    rw [Nat.pow_add, Nat.mul_add, Nat.mul_assoc, Nat.add_assoc]
  have above : (t.num % 256 ^ i + 256 ^ i * (u.num + 256 ^ u.size * r)) / 256 ^ i
      = u.num + 256 ^ u.size * r := by
    rw [Nat.add_mul_div_left _ _ hpi, Nat.div_eq_of_lt (Nat.mod_lt _ hpi), Nat.zero_add]
  have above_u : (u.num + 256 ^ u.size * r) / 256 ^ u.size = r := by
    rw [Nat.add_mul_div_left _ _ hpu, Nat.div_eq_of_lt hu', Nat.zero_add]
  -- the left side, piece by piece
  have lhs : (t.splice i n u).bytes = digits i t.num ++ (digits u.size u.num ++ digits k r) := by
    simp only [bytes, splice, hsize]
    rw [regroup, Nat.add_assoc i u.size k, digits_add i, digits_high, digits_mod, above,
      digits_add u.size, digits_high, above_u]
  -- the right side, piece by piece
  have front : t.bytes.take i = digits i t.num := by
    simp only [bytes, hk, digits_add, Nat.add_assoc]
    rw [List.take_left' (by simp)]
  have back : t.bytes.drop (i + n) = digits k r := by
    simp only [bytes, hk, digits_add (i + n) k]
    rw [List.drop_left' (by simp)]
  rw [lhs, front, back, bytes, List.append_assoc]

/-- When `standsAt` says yes, the words are there, byte for byte. -/
theorem standsAt_sound {t q : Text} {i : Nat} (h : t.standsAt i q = true) :
    (t.bytes.drop i).take q.size = q.bytes := by
  simp only [standsAt, Bool.and_eq_true, Nat.ble_eq] at h
  rw [← slice_bytes h.1]
  simp only [slice, bytes, Nat.eq_of_beq_eq_true h.2]

end Text
end Charta
