<h1 align="center">Leancharta</h1>

<p align="center"><i>The UK's constitutional Acts, and every change to them, as code a computer can check.</i></p>

---

The UK has no single written constitution. Its rules are spread across Acts of Parliament,
each amended many times by later Acts and by orders made under them. Leancharta takes those
Acts from [legislation.gov.uk](https://www.legislation.gov.uk), rebuilds the history of every
provision, word by word, and has [Lean 4](https://lean-lang.org) check it: the text as Parliament
passed it, with every dated change applied in order, must come out as today's official text,
byte for byte.

It starts with three Acts: the **Parliament Acts 1911 and 1949**, which limit the House of Lords'
power to block bills, and the **Human Rights Act 1998**. The list, and why each Act is on it, is
in [`data/canon.json`](data/canon.json).

## What it shows so far

**143 changes, every one dated and traced.** Across 67 provisions of the three Acts, the history
holds 143 amendments: 38 made by later Acts, 50 by statutory instruments, 50 that change only
spacing or quotation marks (Lean checks that no letter or digit moves in those), and 5 that no
annotation explains. All of them replay to today's text, and that is a theorem for each Act.

**Quotations on any day, proved.** From [`Examples.lean`](Leancharta/Examples.lean):

| Theorem | What the kernel checked |
|---|---|
| `lords_three_sessions` | On 15 December 1949, section 2 of the 1911 Act let a Bill the Lords rejected become law after passing the Commons "in three successive sessions". |
| `lords_two_sessions` | From 16 December 1949, when the Parliament Act 1949 received Royal Assent, "in two successive sessions". |
| `five_years_repealed_2011` | Section 7 of the 1911 Act, which cut the longest a Parliament may last from seven years to five, is gone from 15 September 2011 (Fixed-term Parliaments Act 2011). |
| `thirteenth_protocol` | From 22 June 2004, the Human Rights Act gives effect to the Thirteenth Protocol, which abolishes the death penalty in all circumstances, in place of the Sixth. |

**What lasted.** 96% of the words of the Parliament Act 1911 as passed are still in it, 58% of
the 1949 Act's, and 84% of the Human Rights Act's. 23 later Acts and orders changed the three.
Every word written by two of them is gone: the Human Rights Act 1998 (Amendment No. 2) Order 2001,
whose 1,140-word derogation was removed on 8 April 2005, and the Transfer of Functions
(Miscellaneous) Order 2001, reversed in 2003.

**Who holds the power.** The Human Rights Act's powers over new protocols, derogations and
reservations (sections 1 and 14 to 16) moved from the Secretary of State to the Lord Chancellor
on 26 November 2001, and back on 19 August 2003. The same 2003 order took the Lord Chancellor out
of the rule-making powers in sections 2, 7 and 20; an order of 2005 put the Lord Chancellor back,
from 12 January 2006.

**Time limits.** The three Acts set 22 periods in their own words. Four have gone: the Lords'
delay of "three successive sessions" and "two years" (two and one from 1949), and the seven and
five years of section 7 of the 1911 Act (repealed 2011). The one year to bring a human rights
claim and the 60 and 120 days for remedial orders are unchanged since 1998; a 2021 Act added
6 years and 12 months for claims about overseas military operations.

Each of these dates is a theorem in [`Findings.lean`](Leancharta/Findings.lean), and the site draws
all three: [`tools/analyse.py`](tools/analyse.py) computes them into
[`data/analysis.json`](data/analysis.json).

**Every inserted passage is in its source.** An amendment quotes the words it puts in, so each
passage an Act or order inserted should stand in that Act or order's own text.
[`tools/quotes.py`](tools/quotes.py) fetches each source as first enacted or made and looks.
All 47 passages long enough to check (two words and eight letters or more) stand, letter for
letter, in the very provision their annotation cites. Three match once the comparison of
versions is read one word or bracket over, and one (two definitions put in by one paragraph) in
two parts. Lean checks each against the lines of its source:
[`Quotations.lean`](Leancharta/Quotations.lean), theorem `all_found`. 41 shorter passages, such
as "two" or "second", are counted but not checked.

**Most of the Human Rights Act's changes were routine.** Of its 50 changes by statutory
instrument, 26 move a function between the Lord Chancellor and a Secretary of State, 10 concern
the UK's derogations from the Convention, 6 bring in the Thirteenth Protocol, 4 are remedial
orders made after a court found a provision incompatible with the Convention, and 4 come from
two other orders.

**A derogation, in and out.** Schedule 3 Part I held the UK's 1988 derogation about detention in
Northern Ireland. It was removed on 1 April 2001, a new derogation about detention after the
attacks of 11 September 2001 was inserted on 20 December 2001, and that one was removed on
8 April 2005. Each step is traced to the order that made it.

**Small faults in the official data.** Listed for checking, not as legal errors:

- Legislation.gov.uk's "as enacted" text of the Parliament Act 1911 has three transcription
  slips: stray words ("A.D. HH 1." and "Provisional") and "for" garbled as "Â£or".
  [`data/unexplained.json`](data/unexplained.json)
- Its version of the Human Rights Act dated 9 November 1998 already contains Schedule 2
  paragraph 7, which its own annotation says was inserted on 27 July 2000.
  [`data/mismatched_dates.json`](data/mismatched_dates.json)
- It records four changes to how section 3 of the Human Rights Act applies (exclusions made by
  Acts of 2023 and 2024) that it has not yet written into its annotations. They change how the
  section applies, not its words. [`data/outstanding.json`](data/outstanding.json)

## The threads

[`site/`](site) draws every word of the three Acts as threads, coloured by who wrote them: cream
as first passed, green by a later Act, red by a statutory instrument. Press play to watch the
law change from 1911 to today, drag the timeline to any day, or hover a thread to read it.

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
5. **Check against the sources** ([`tools/quotes.py`](tools/quotes.py)). Every inserted passage
   looked for in the Act or order credited with it, as first enacted or made.
6. **Analyse** ([`tools/analyse.py`](tools/analyse.py)). What lasted, which office each
   provision names over time, and every time limit, from the histories alone.
7. **Audit** ([`tools/audit.sh`](tools/audit.sh)). No `sorry`, no `native_decide`, nothing but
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
python3 tools/quotes.py && python3 tools/analyse.py
python3 tools/gen_lean.py && lake build && bash tools/audit.sh && python3 site/build.py
```

## Limits

- The history is built from legislation.gov.uk's own versions, so the replay theorem checks that
  this history is complete and consistent with those versions, not that the versions are right.
  The checks that can disagree with the official record are the lists of faults above.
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

- More of the canon: the Parliament Act's companions (Fixed-term Parliaments Act 2011,
  Dissolution and Calling of Parliament Act 2022), the devolution Acts, the Constitutional Reform
  Act 2005.
- When each provision came into force, as well as what it said.
- A language for writing a bill and testing what it would change.

## Sources and licence

Legislation is © Crown copyright, from legislation.gov.uk, reused under the
[Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
Code and proofs are under the [Apache License 2.0](LICENSE); see [NOTICE](NOTICE).
