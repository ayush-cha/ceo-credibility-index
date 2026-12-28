# Management language pilot

The [dashboard](https://ayush-cha.github.io/ceo-credibility-index/language.html) compares opening remarks by Dara Khosrowshahi and Mark Zuckerberg. The five PDF links, page numbers, cue sets, and AI annotations are in data/calls.json. Each call links to a reviewed reporting date in the financial ledger. The collection covers Uber Q1 and Q3 2026 and Meta Q1 through Q3 2026. Uber Q2 is missing. Compare only the periods displayed.

## Reproducing the screen

1. Open the issuer-hosted transcript linked from the dashboard. Select the CEO's first speaking turn through the end of opening remarks, excluding the speaker heading, page numbers, running headers, IR and analyst speech. For Uber stop before the operator handoff. For Meta stop before Susan Li's heading. Retain the CEO's greeting. Review line breaks and PDF artifacts.
2. Run `python language.py < opening.txt` locally. Keep raw text outside the public repository. The command normalises whitespace and apostrophes, expands selected contractions and splits on whitespace following sentence punctuation. Abbreviations can create extra segments. A cue is a distinct vocabulary word per sentence. The negation flag is sentence-wide and can refer to an unrelated clause.
3. Compare the output with the source. Store only derived features and source metadata. Review cue-bearing sentences in context. Label definite future claims firm, hedged or conditional outlooks qualified, and historical observations or opinions without an outlook other. Mixed claims require judgement. Here AI supplied the reference labels from transcript context and excerpts. No independent analyst has adjudicated them. Treat each reference as provisional.
4. Run `python build.py` and `python -m unittest`. The current split is frozen to this pilot. Extend dates, labels, dashboard notes and validation fixtures together before adding more calls. Collection is manual and separate from the daily SEC workflow.

## Model and evaluation

The model fits multinomial naive Bayes with empirical class priors and add-one smoothing to the cue sets from Uber Q1 and Meta Q1 and Q2. It ignores unseen tokens. The model receives no company identifiers or financial results. It predicts one of three labels for each cue-bearing sentence. The chart uses all opening sentences as denominator. Gray combines other and unscreened sentences. A change in share may simply reflect a different number of sentences.

Q3 calls are excluded from model fitting. The vocabulary and reference labels were developed with access to the transcript collection, so this measures internal agreement. The two test CEOs also appear in training. Of 46 screened test sentences, 39 came from Meta. The classifier matched 34 AI labels, including 8 of 8 firm and 12 of 16 qualified examples. It misclassified 8 of 22 other examples as qualified. The most frequent test label alone matches 22. This check cannot estimate missed forecasts outside the vocabulary, establish a speaker's true confidence or support a credibility ranking. Human annotation of entire unseen calls, including other issuers, is needed before wider use.
