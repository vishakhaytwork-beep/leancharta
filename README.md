<h1 align="center">Leancharta</h1>

<p align="center"><i>The UK's constitutional Acts, and every change to them, as code a computer can check.</i></p>

---

The UK has no single written constitution. Its rules are spread across Acts of Parliament,
each amended many times by later Acts and by orders made under them. Leancharta takes those
Acts from [legislation.gov.uk](https://www.legislation.gov.uk), rebuilds the history of every
provision, word by word, and has [Lean 4](https://lean-lang.org) check it: the text as Parliament
passed it, with every dated change applied in order, must come out as today's official text,
byte for byte.

It covers thirteen Acts, from the **Bill of Rights 1689** to the **Dissolution and Calling of
Parliament Act 2022**: the Crown (Bill of Rights, Act of Settlement, Succession to the Crown Act
2013), the Union (Union with Scotland Act 1706), Parliament (Parliament Acts 1911 and 1949, Life
Peerages Act 1958, House of Lords Act 1999, Fixed-term Parliaments Act 2011, Dissolution and
Calling of Parliament Act 2022), rights (Human Rights Act 1998) and Europe (European Communities
Act 1972, European Union (Withdrawal) Act 2018). The list, and why each Act is on it, is in
[`data/canon.json`](data/canon.json).

## What it shows so far

**2,008 changes, every one dated and traced.** Across 504 provisions of the thirteen Acts, the
history holds 2,008 amendments: 1,187 made by later Acts, 209 by statutory instruments, 522 that
change only spacing or quotation marks (Lean checks that no letter or digit moves in those), and
90 that no annotation explains, listed in [`data/unexplained.json`](data/unexplained.json). All of
them replay to today's text, and that is a theorem for each Act.

**Quotations on any day, proved.** From [`Examples.lean`](Leancharta/Examples.lean) and
[`Findings.lean`](Leancharta/Findings.lean):

| Theorem | What the kernel checked |
|---|---|
| `lords_two_sessions` | From 16 December 1949, a Bill the Lords rejected could become law after passing the Commons "in two successive sessions", not three. |
| `hereditary_exception_removed` | The exception keeping 90 hereditary peers in the House of Lords (House of Lords Act 1999, section 2) is gone from 29 April 2026, taken out by the House of Lords (Hereditary Peers) Act 2026. |
| `early_election_rule_repealed` | The Fixed-term Parliaments Act 2011's rule for early general elections is gone from 24 March 2022, |
| `dissolution_powers_back` | when the powers it replaced became "exercisable again, as if the Fixed-term Parliaments Act 2011 had never been enacted". |
| `eca_gone` | Section 2(1) of the European Communities Act 1972, which gave European law effect in the UK, is gone from 31 December 2020. |
| `gender_no_precedence` | In the succession to the Crown, gender gives no precedence to anyone born after 28 October 2011. |
| `article_nine_today` | Article 9 of the Bill of Rights, on freedom of speech in Parliament, stands today in the spelling of 1689. |
| `thirteenth_protocol` | From 22 June 2004, the Human Rights Act gives effect to the Thirteenth Protocol, which abolishes the death penalty in all circumstances. |

**What lasted.** Of the words as passed, 95% of the Bill of Rights is still there, 86% of the Act
of Settlement, 93% of the Parliament Act 1911, 84% of the Human Rights Act and 63% of the
European Union (Withdrawal) Act 2018; none of the European Communities Act 1972 or the
Fixed-term Parliaments Act 2011, both repealed. 91 later Acts and orders changed the thirteen, and
every word written by 27 of them is gone, among them the 1,140-word derogation that the Human
Rights Act 1998 (Amendment No. 2) Order 2001 put into the Human Rights Act, removed on 8 April 2005.

**Who holds the power.** The Human Rights Act's powers over new protocols, derogations and
reservations (sections 1 and 14 to 16) moved from the Secretary of State to the Lord Chancellor
on 26 November 2001, and back on 19 August 2003. The same 2003 order took the Lord Chancellor out
of the rule-making powers in sections 2, 7 and 20; an order of 2005 put the Lord Chancellor back,
from 12 January 2006.

**Time limits.** The Acts set 80 periods in their own words, and 30 have gone: among them the
Lords' delay of "three successive sessions" and "two years" (two and one from 1949), the longest
a Parliament may last in section 7 of the 1911 Act (repealed 2011), and the Fixed-term Parliaments
Act's 14 days and 30 days (repealed 2022). The one year to bring a human rights claim is unchanged
since 1998.

**Every inserted passage looked for in its source.** An amendment quotes the words it puts in, so
each passage an Act or order inserted should stand in that Act or order's own text, as first
enacted or made. [`tools/quotes.py`](tools/quotes.py) looks. Of 422 passages long enough to check
(two words and eight letters or more), 393 stand, letter for letter, in the very provision their
annotation cites, 8 elsewhere in the same source, and 21 were not found. Those examined are
amendments made on the same day that run together in this history: three match once the 2023
renaming of "retained" EU law to "assimilated" law, made the same day, is undone. None has been
shown to be an error in the official text. Lean checks each passage found against the lines of
its source, one theorem per passage: [`Quotations.lean`](Leancharta/Quotations.lean).

**Pointing at nothing.** In force today, the Acts make 423 references to their own sections and
Schedules. 8 point at something no longer there, listed in
[`data/references.json`](data/references.json). Section 5 of the House of Lords Act 1999 still
speaks of peers "excepted from section 1 by virtue of section 2", a section taken out in 2026;
section 25 of the European Union (Withdrawal) Act 2018 still brings into force sections since
repealed. 62 references name an Act since repealed as a whole; all but 8 do so on purpose, in
repealing it, saving its effects or defining law by what it was.

**Small faults in the official data.** Listed for checking, not as legal errors:

- Legislation.gov.uk's "as enacted" text of the European Communities Act 1972 dates the Treaty of
  Accession "22nd January 1927"; it was signed in 1972, as the revised text says.
- Its "as enacted" text of the Parliament Act 1911 has stray words ("A.D. HH 1." and
  "Provisional") and "for" garbled as "Â£or".
- Its version of the Human Rights Act dated 9 November 1998 already contains Schedule 2
  paragraph 7, which its own annotation says was inserted on 27 July 2000.
  [`data/mismatched_dates.json`](data/mismatched_dates.json)
- It records four changes to how section 3 of the Human Rights Act applies (exclusions made by
  Acts of 2023 and 2024) that it has not yet written into its annotations. They change how the
  section applies, not its words. [`data/outstanding.json`](data/outstanding.json)

**Most of the Human Rights Act's changes were routine.** Of its 50 changes by statutory
instrument, 26 move a function between the Lord Chancellor and a Secretary of State, 10 concern
the UK's derogations from the Convention, 6 bring in the Thirteenth Protocol, 4 are remedial
orders made after a court found a provision incompatible with the Convention, and 4 come from
two other orders.

## The threads

[`site/`](site) draws every word of the thirteen Acts as threads, coloured by who wrote them: cream
as first passed, green by a later Act, red by a statutory instrument. Press play to watch the
law change from 1689 to today, drag the timeline to any day, or hover a thread to read it.

```sh
python3 site/build.py              # writes site/data.json and site/dist/index.html
python3 -m http.server -d site     # then open http://localhost:8000
```

`site/dist/index.html` is the same page in one file, to open directly or share.

## How it works

1. **Fetch** ([`tools/fetch.py`](tools/fetch.py)). For each Act, legislation.gov.uk's XML as
   enacted, as it stood from each date it changed, and its feed of recorded changes. Every file's
   address and sha256 go in [`data/MANIFEST.json`](data/MANIFEST.json).
2. **Read** ([`tools/clml.py`](tools/clml.py)). Each version becomes provisions of plain text,
   written the same way every time, with a note of where each annotated change falls. Text the
   XML marks as no longer in force on that version's day is left out.
3. **History** ([`tools/history.py`](tools/history.py)). Each provision's versions are compared
   word by word. Each difference becomes an edit (find these exact words here, put those there),
   traced to the Act or order its annotation names and dated by the annotation, or by Royal
   Assent where an old annotation gives no date. The edits are replayed in Python before anything
   is written.
4. **Lean** ([`tools/gen_lean.py`](tools/gen_lean.py)). One file per Act in
   [`Leancharta/Acts`](Leancharta/Acts), each ending in three theorems proved by `decide +kernel`:
   `replays`, `traced` (every byte of today's text is traced to the enacted text or an amendment)
   and `typesetting_only` (amendments marked editorial change no letter or digit).
5. **References** ([`tools/references.py`](tools/references.py)). Every reference to a section or
   Schedule of the same Act checked against today's text, and every Act named looked up on
   legislation.gov.uk.
6. **Check against the sources** ([`tools/quotes.py`](tools/quotes.py)). Every inserted passage
   looked for in the Act or order credited with it, as first enacted or made.
7. **Analyse** ([`tools/analyse.py`](tools/analyse.py)). What lasted, which office each
   provision names over time, and every time limit, from the histories alone.
8. **Audit** ([`tools/audit.sh`](tools/audit.sh)). No `sorry`, no `native_decide`, nothing but
   Lean's standard axioms.

**Texts are stored as numbers.** A provision is stored as its bytes read as one number in base 256, so
cutting words out or checking a quotation is division and comparison, which Lean's kernel does
natively on numbers of any size. [`Text.splice_bytes`](Leancharta/Kernel/Text.lean) proves that
this arithmetic is text editing.

## Use the Lean

You need [elan](https://github.com/leanprover/elan). There is no Mathlib; a build takes under a minute.

```sh
lake build
bash tools/audit.sh
```

```lean
import Leancharta
open Charta

-- what a provision said at the end of a day (yyyymmdd)
#eval (PA1911.s2.asOf 19491215).map Text.toStr

-- a quotation the kernel checks against the history
example : HRA1998.s1.reads 20040622 words!"Article 1 of the Thirteenth Protocol" = true := by decide +kernel
```

To rebuild everything from the sources:

```sh
python3 tools/fetch.py && python3 tools/history.py && python3 tools/effects.py
python3 tools/quotes.py && python3 tools/references.py && python3 tools/analyse.py
python3 tools/gen_lean.py && lake build && bash tools/audit.sh && python3 site/build.py
```

## Limits

- The history is built from legislation.gov.uk's own versions, so the replay theorem checks that
  this history is complete and consistent with those versions, not that the versions are right.
  The checks that can disagree with the official record are the lists of faults above.
- Legislation.gov.uk has no text of the Union with Scotland Act 1706 as enacted, only an image, so
  its history starts from its first revised version, 1 February 1991, and the site says so.
- For text not yet in force, a version can already carry amendments made later; where moving such
  an edit to its annotation's date would put it out of order, it keeps the version's date (36 edits,
  most in the European Union (Withdrawal) Act 2018, listed in `data/mismatched_dates.json`).
- Two amendments that take effect on the same day can run together into one edit.
- References are found by reading the text, and told apart from references to other Acts by their
  wording; a few may be misread.
- Revised versions of Acts older than 1991 start on 1 February 1991; changes before then are dated
  by their annotation or by the amending Act's Royal Assent. The Parliament Act 1949 says it is
  to be treated as having had effect from the start of the session in which its Bill began (1947);
  its edits are dated by Royal Assent.
- Headings, and text that applies only in some parts of the UK, are not tracked yet.
- The theorems check wording only. How a court would read that wording is outside them.
- Built with the help of an AI assistant, and not reviewed by lawyers. If something is wrong,
  please open an issue.

This is not an official source of the law and not legal advice. The official text is at
[legislation.gov.uk](https://www.legislation.gov.uk).

## Next

- More of the canon: the devolution Acts (Scotland Act 1998, Northern Ireland Act 1998, Government
  of Wales Act 2006) and the Constitutional Reform Act 2005.
- The courts: declarations of incompatibility under the Human Rights Act, and the remedial orders
  that answered them.
- When each provision came into force, as well as what it said.
- A language for writing a bill and testing what it would change.

## Sources and licence

Legislation is © Crown copyright, from legislation.gov.uk, reused under the
[Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
Code and proofs are under the [Apache License 2.0](LICENSE); see [NOTICE](NOTICE).
