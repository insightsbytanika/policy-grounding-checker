# Project notes

The tool checks whether a support answer matches a policy. It returns a verdict, evidence, a reason, and an action for each claim.

## What I did

I used Codex to build the Python checker, added examples and tests, and ran a 15 answer exam with manually chosen labels. The exam counts wrong answers marked supported because those can send incorrect information to customers.

## What broke and what I did

- The original tokenizer dropped Hindi vowel marks. I preserved the marks and added a test for दिन versus दान.
- Some contractions were missed. I normalized them and added a test for matching and opposite meanings.
- Some equivalent English wording was missed. I added limited rules for return wording, numbers before time units, and nonrefundable fees.
- The first Git push needed network permission. I retried with permission and it succeeded.

## Run

~~~sh
python checker.py examples/policy.txt examples/partial.txt
python -m unittest -v
python exam.py
~~~

## One thing I would change

I would use a separate set of real policy questions to measure false supported results on unseen examples. The current exam is small and was used while developing the rules.