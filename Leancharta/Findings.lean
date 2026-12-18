import Leancharta.Kernel.Syntax
import Leancharta.Kernel.Quote
import Leancharta.Acts.PA1911
import Leancharta.Acts.HRA1998
/-!
# Findings, checked

The claims the site and README make about these Acts, each as a statement about wording on a
day that the kernel checks against the histories in `Leancharta/Acts`. Days are yyyymmdd.
-/

namespace Charta.Findings
open Charta

/-! ## Derogations: in, out, in again, out

Schedule 3 Part I holds the text of a derogation, a notice that the UK is departing from part of
the Convention in an emergency. -/

/-- As enacted, it held the derogation about detention connected with Northern Ireland. -/
theorem ni_derogation_until_2001 :
    HRA1998.sch3_p1_text.reads 20010331 words!"terrorism connected with the affairs of Northern Ireland" = true := by
  decide +kernel

/-- Removed on 1 April 2001 by the Human Rights Act (Amendment) Order 2001. -/
theorem ni_derogation_removed :
    HRA1998.sch3_p1_text.reads 20010401 words!"terrorism connected with the affairs of Northern Ireland" = false := by
  decide +kernel

/-- From 20 December 2001, a new derogation about detention after the attacks of 11 September. -/
theorem terrorism_derogation_2001 :
    HRA1998.sch3_p1_text.reads 20011220 words!"The terrorist attacks in New York, Washington, D.C. and Pennsylvania" = true := by
  decide +kernel

/-- Still there on 7 April 2005, -/
theorem terrorism_derogation_until_2005 :
    HRA1998.sch3_p1_text.reads 20050407 words!"The terrorist attacks in New York, Washington, D.C. and Pennsylvania" = true := by
  decide +kernel

/-- and gone from 8 April 2005 (the Human Rights Act 1998 (Amendment) Order 2005). -/
theorem terrorism_derogation_removed :
    HRA1998.sch3_p1_text.reads 20050408 words!"The terrorist attacks in New York, Washington, D.C. and Pennsylvania" = false := by
  decide +kernel

/-! ## Who holds the power

Section 1(4) lets a minister amend the Act by order to give effect to a new protocol to the
Convention. Sections 14 to 16 give the derogation and reservation powers to the same office. -/

theorem protocols_secretary_1998 :
    HRA1998.s1.reads 20011125 words!"The Secretary of State may by order make such amendments" = true := by
  decide +kernel

/-- 26 November 2001: the Transfer of Functions (Miscellaneous) Order 2001 gave it to the Lord Chancellor. -/
theorem protocols_lord_chancellor_2001 :
    HRA1998.s1.reads 20011126 words!"The Lord Chancellor may by order make such amendments" = true := by
  decide +kernel

/-- 19 August 2003: the Secretary of State for Constitutional Affairs Order 2003 gave it back. -/
theorem protocols_secretary_2003 :
    HRA1998.s1.reads 20030819 words!"The Secretary of State may by order make such amendments" = true := by
  decide +kernel

/-- Rules of court under section 2 were for "the Lord Chancellor or the Secretary of State". -/
theorem rules_both_1998 :
    HRA1998.s2.reads 20030818 words!"by the Lord Chancellor or the Secretary of State" = true := by
  decide +kernel

/-- From 19 August 2003 the Lord Chancellor was taken out of section 2, -/
theorem rules_lord_chancellor_out_2003 :
    HRA1998.s2.reads 20030819 words!"Lord Chancellor" = false := by
  decide +kernel

/-- and put back from 12 January 2006 (Transfer of Functions (Lord Chancellor and Secretary of
State) Order 2005). -/
theorem rules_lord_chancellor_back_2006 :
    HRA1998.s2.reads 20060112 words!"the Lord Chancellor or the Secretary of State" = true := by
  decide +kernel

/-! ## Time limits -/

/-- Under the 1911 Act, two years had to pass between a Bill's second reading in the Commons in
the first session and its passing in the last; -/
theorem two_years_until_1949 :
    PA1911.s2.reads 19491215 words!"unless two years have elapsed" = true := by
  decide +kernel

/-- from 16 December 1949, one year. -/
theorem one_year_from_1949 :
    PA1911.s2.reads 19491216 words!"unless one year has elapsed" = true := by
  decide +kernel

/-- Section 7A, inserted from 30 June 2021, sets a limit of 6 years for proceedings about
overseas military operations. -/
theorem overseas_six_years :
    HRA1998.s7A.reads 20210630 words!"the end of the period of 6 years" = true := by
  decide +kernel

/-- The day before, there was no section 7A. -/
theorem no_section_7A_before :
    HRA1998.s7A.asOf 20210629 = none := by
  decide +kernel

end Charta.Findings
