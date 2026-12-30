# Grounded or not

**The first version passed all 4 of its tests. It also marked 10 out of 10 tricky claims `supported`, and none of them should have been. The current version catches 8 of those 10. Two still get through.**

A small checker that compares a support answer with a policy, claim by claim, so a support team can see what the policy backs and what needs a second look.

## Run

Python 3.10 or newer. No installation or API key.
```sh
python checker.py examples/policy.txt examples/partial.txt
python -m unittest -v    # 17 tests
python exam.py           # 15 labeled answers

```

To also flag required facts the answer left out (one policy statement per line):
```sh
python checker.py examples/policy.txt examples/supported.txt --required-facts examples/required.txt

```

VS Code tasks for the tests and examples are in `.vscode/tasks.json`.

## My decisions

- **Keep it small.** Plain Python, no paid API, no website.
- **Every claim gets a verdict,** with the evidence and the reason.
- **A verdict has to lead somewhere:**

| Verdict        | Meaning                                          | Action |
| -------------- | ------------------------------------------------ | ------ |
| `supported`    | Matches the policy wording after normalization   | pass   |
| `partial`      | Some words overlap, not verified                 | review |
| `contradicted` | A number or a "not" differs, or a known conflict | fail   |
| `unsupported`  | No close statement found                         | fail   |

- **False `supported` is the number I care about most,** because it can give a customer a wrong policy promise.
- **Matching rules stay narrow.** `wasn't` equals `was not`, `five business days` equals `5 business days`, `non-refundable` equals `not refundable`, and a lone "Yes" is not treated as a claim of its own. There is one specific conflict rule for shipping fees.

## What broke and how it was fixed

First commit (`22de2c8`) against commit `1275555`, same inputs, shown as policy → answer:

| Input                                                               | First     | Now           | Fix                               |
| ------------------------------------------------------------------- | --------- | ------------- | --------------------------------- |
| `दिन` → `दान` (day, donation)                                       | supported | unsupported   | Keep vowel marks                  |
| `দিন` → `দান` (same, Bengali)                                       | supported | unsupported   | Keep vowel marks                  |
| "fee is ₹500" → "fee is 500"                                        | supported | partial       | Keep currency signs               |
| "take <5 days" → "take 5 days"                                      | supported | partial       | Keep comparison signs             |
| "We refund 1/2" → "We refund 1 2"                                   | supported | partial       | Keep `/`                          |
| "...30 days; only for unopened items" → "...30 days"                | supported | partial       | Do not split policy at `;`        |
| "Staff must never say that ⏎ shipping is free" → "Shipping is free"  | supported | unsupported   | A line wrap is not a sentence end |
| "Only for unopened items:" + list → list item                       | supported | partial       | Attach the heading to each item   |
| Same, with a blank line before the list                             | supported | **supported** | Not fixed                         |
| "...30 days. This applies only to unopened items." → first sentence | supported | **supported** | Not fixed                         |

I also fixed list handling in answers: bullet dashes counted as words, and `1.` or `2)` created extra claims. These inputs were chosen to break the checker, so 8 of 10 is not an accuracy score.

## How I worked with the agent

I built this with Codex. I reviewed the checker, identified concrete failure cases, and shared them with Codex. We fixed the issues with regression tests. For the last list and condition fixes I asked for the failing test first.

### What I pointed out

- **Language differences.** I showed that Hindi and Bengali words could lose vowel marks and incorrectly match.
- **Symbols changing meaning.** I flagged that `₹500` could match `500`, and `<5 days` could match `5 days`.
- **Missing conditions.** I pointed out that splitting a policy at `;` could separate a return rule from “only for unopened items.”
- **Separate answer claims.** I noticed that keeping policy conditions together also stopped answers from being split at semicolons. I asked for separate handling.
- **List formatting.** I flagged bullet markers being counted as words and numbered lists creating extra claims. I asked for list markers to be removed while preserving decimals such as `2.5`.
- **Conditions above lists.** I showed that a heading such as “Only for unopened items” could be lost. I asked for the heading to stay attached to each policy item.
- **False confidence from passing tests.** I asked for a labeled exam that counts incorrect `supported` verdicts.

What did not go smoothly:

- The first tests passed while the bugs in the table were still there.
- Keeping the policy together at `;` also stopped the answer from being split, so two claims got one verdict. They are now split separately.
- Ending a heading's condition at a blank line was a rule that left a gap.

## Where it still gets it wrong

- It matches words, not meaning. "You can return an item within 30 days" is rejected although it is a fair paraphrase.
- The two rows marked "Not fixed".
- Nested lists, ambiguous conditions and long compound claims can be missed.
- Any policy line ending in `:` becomes a condition for its list, even if it is only a heading.
- An empty answer returns no verdicts, so it must not count as a pass.
- `exam.py` scores 15/15 with 0 false `supported`. It is a small development set and does not show accuracy on unseen policies.

## One thing I would change

**The rules have only met questions that were written to test them.**

I would collect real policy questions into a separate labeled set, measure how many wrong claims come back `supported`, and read every one of those mistakes. The question I would ask of each is **"What did this claim leave behind?"** A return rule without "only for unopened items" looks true and still misleads the customer.
