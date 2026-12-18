import Leancharta.Kernel.Syntax
import Leancharta.Kernel.Quote
import Leancharta.Acts.BOR1688
import Leancharta.Acts.PA1911
import Leancharta.Acts.ECA1972
import Leancharta.Acts.HRA1998
import Leancharta.Acts.HLA1999
import Leancharta.Acts.FTPA2011
import Leancharta.Acts.SCA2013
import Leancharta.Acts.DCPA2022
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

/-! ## Hereditary peers -/

/-- Section 2 of the House of Lords Act 1999 kept 90 hereditary peers in the House, -/
theorem hereditary_exception_until_2026 :
    HLA1999.s2.reads 20260428 words!"At any one time 90 people shall be excepted from section 1" = true := by
  decide +kernel

/-- until the House of Lords (Hereditary Peers) Act 2026 took it out, from 29 April 2026. -/
theorem hereditary_exception_removed :
    HLA1999.s2.reads 20260429 words!"At any one time 90 people shall be excepted from section 1" = false := by
  decide +kernel

/-! ## Dissolving Parliament -/

/-- The Fixed-term Parliaments Act 2011 set when an early general election could take place, -/
theorem early_election_rule_until_2022 :
    FTPA2011.s2.reads 20220323 words!"An early parliamentary general election is to take place if" = true := by
  decide +kernel

/-- until the Dissolution and Calling of Parliament Act 2022 repealed it from 24 March 2022, -/
theorem early_election_rule_repealed :
    FTPA2011.s2.reads 20220324 words!"An early parliamentary general election is to take place if" = false := by
  decide +kernel

/-- and brought back the powers the 2011 Act had replaced. -/
theorem dissolution_powers_back :
    DCPA2022.s2.reads 20220324 words!"are exercisable again, as if the Fixed-term Parliaments Act 2011 had never been enacted" = true := by
  decide +kernel

/-! ## European law -/

/-- Section 2(1) of the European Communities Act 1972, which gave European law effect, stood until
the end of the transition period, -/
theorem eca_until_2020 :
    ECA1972.s2.reads 20201230 words!"All such rights, powers, liabilities, obligations and restrictions" = true := by
  decide +kernel

/-- and was gone from 31 December 2020. -/
theorem eca_gone :
    ECA1972.s2.reads 20201231 words!"All such rights, powers, liabilities, obligations and restrictions" = false := by
  decide +kernel

/-! ## The Crown -/

/-- In the succession to the Crown, gender gives no precedence to anyone born after 28 October 2011. -/
theorem gender_no_precedence :
    SCA2013.s1.reads 20261117 words!"the gender of a person born after 28 October 2011 does not give that person" = true := by
  decide +kernel

/-- Article 9 of the Bill of Rights stands today in the words of 1689. -/
theorem article_nine_today :
    BOR1688.preamble.reads 20261117 words!"That the Freedome of Speech and Debates or Proceedings in Parlyament ought not to be impeached or questioned in any Court or Place out of Parlyament" = true := by
  decide +kernel

end Charta.Findings
