import Leancharta.Kernel.Syntax
import Leancharta.Kernel.Quote
import Leancharta.Acts.PA1911
import Leancharta.Acts.HRA1998
/-!
# Quotations, checked

Each theorem states what a provision's wording was on one day; the kernel checks it against
the history in `Leancharta/Acts`. Days are yyyymmdd.
-/

namespace Charta.Examples
open Charta

/-! ## The Lords' delaying power -/

/-- Until the Parliament Act 1949 received Royal Assent, a Bill the Lords rejected became law
only after passing the Commons in three successive sessions. -/
theorem lords_three_sessions :
    PA1911.s2.reads 19491215 words!"passed by the House of Commons in three successive sessions" = true := by
  decide +kernel

/-- From 16 December 1949, two. -/
theorem lords_two_sessions :
    PA1911.s2.reads 19491216 words!"passed by the House of Commons in two successive sessions" = true := by
  decide +kernel

/-- And "three" was gone. -/
theorem lords_not_three :
    PA1911.s2.reads 19491216 words!"in three successive sessions" = false := by
  decide +kernel

/-! ## How long a Parliament may last -/

/-- Section 7 of the 1911 Act cut the longest a Parliament may last from seven years to five. -/
theorem five_years_until_2011 :
    PA1911.s7.reads 20110914 words!"Five years shall be substituted for seven years" = true := by
  decide +kernel

/-- The Fixed-term Parliaments Act 2011 repealed it from 15 September 2011. -/
theorem five_years_repealed_2011 :
    PA1911.s7.reads 20110915 words!"Five years shall be substituted for seven years" = false := by
  decide +kernel

/-! ## The death penalty in the Human Rights Act -/

/-- As passed, the Act gave effect to the Sixth Protocol, which abolished the death penalty
in peacetime. -/
theorem sixth_protocol :
    HRA1998.s1.reads 20040621 words!"Articles 1 and 2 of the Sixth Protocol" = true := by
  decide +kernel

/-- From 22 June 2004, the Thirteenth Protocol, which abolishes it in all circumstances. -/
theorem thirteenth_protocol :
    HRA1998.s1.reads 20040622 words!"Article 1 of the Thirteenth Protocol" = true := by
  decide +kernel

end Charta.Examples
