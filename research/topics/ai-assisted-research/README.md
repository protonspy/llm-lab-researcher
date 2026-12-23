---
title: Research with AI, from documents to a validated result
question: When a team uses AI to research from documents, what makes its conclusions hold up, from the first hypothesis to validation?
updated: 2026-12-23
hypotheses:
  - id: H1
    says: Checking the text decides. Conclusions fail because nobody independent compares them with their sources.
    rivals: [H2, H3, H4, H5]
    predicts: With the same model and documents, an independent check against the source removes more errors than the same budget spent on more search or more agents.
    for: ["2612.32678#C2", "2612.32678#C3", "2509.08713#C1", "2612.02507#C3"]
    against: ["2611.29687#C2", "2611.29687#C4", "2612.32678#C1", "2612.32678#C5", "2605.19196#C1", "2607.20527#C2", "2607.20527#C6", "2608.28643#C1"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H2
    says: Finding decides. Given the right documents, current models already read and combine them about as well as experts.
    rivals: [H1, H3, H4, H5]
    predicts: Handing the system the right documents closes most of the distance to expert answers, for looking a fact up and for combining studies alike.
    for: ["2610.29812#C1", "2611.37125#C2", "2611.05459#C1", "2605.09661#C2"]
    against: ["2505.22787#C1", "2505.22787#C2", "2612.21062#C1", "2612.21062#C2", "2611.41125#C1", "2611.05459#C2", "2611.05459#C6", "2611.37125#C3", "2608.28643#C2"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H3
    says: Spending decides. Teams of agents do better because they use more tokens and more tries, not because roles are divided.
    rivals: [H1, H2, H4, H5]
    predicts: At equal tokens, one agent matches a team of agents.
    for: ["2612.28759#C1", "2612.28759#C5", "2611.32606#C1", "2604.02460#C1", "2606.13003#C1"]
    against: ["2609.01870#C1", "2609.01870#C2", "2612.28759#C4", "2612.35149#C1", "2609.19759#C7", "2611.32606#C2"]
    challenged: 2026-12-23
    verdict: refuted
  - id: H4
    says: Human judgement decides. AI makes research faster, and experts who choose the question and filter the hypotheses make it valid.
    rivals: [H1, H2, H3, H5]
    predicts: Hypotheses chosen by AI alone are confirmed less often than those filtered by experts, and the difference stays when the AI gets more budget and better checks.
    for: ["2612.23740#C6"]
    verdict: open
  - id: H5
    says: Testing again decides. A conclusion holds when it survives a test, fixed in advance, on evidence its author could not touch. Reading the report, by machine or expert, catches little.
    rivals: [H1, H2, H3, H4]
    predicts: Withheld data, a re-run or a test fixed in advance removes most false findings, and review of the finished report leaves most of them in.
    for: ["2612.23740#C1", "2612.23740#C2", "2611.04070#C3", "2611.04070#C6", "2207.07048#C2", "2207.07048#C4", "2505.11855#C1"]
    against: ["2611.00643#C4", "2612.23740#C5", "2607.01507#C4", "2612.02507#C2", "2612.02507#C3", "2612.15554#C1", "2612.15333#C6", "2611.17052#C1"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H6
    says: Reading the report, comparing it with its sources and running the analysis again each have blind spots that a stronger or repeated reader does not close. Reworded on 2026-12-23, because the first version could hardly fail, and with the results listed below already known.
    rivals: [H1, H3, H5]
    predicts: With kinds of error assigned to safeguards beforehand, two safeguards each beat the other on their own kind, and a combination named beforehand beats the best single safeguard repeated to the same cost, with no more false alarms on clean copies. It fails if one safeguard is within 5 points of the best on every kind, or if repetition does as well as the combination.
    for: ["2612.06170#C1", "2612.06170#C2", "2612.06170#C5", "2611.23250#C1", "2611.23250#C3"]
    against: ["2611.17052#C4", "2611.17052#C6", "2610.01471#C1", "2611.23250#C2"]
    challenged: 2026-12-23
    verdict: open
---

# Research with AI, from documents to a validated result

When a team uses AI to research from documents, what makes its conclusions hold up, from the first hypothesis to validation?

## Answer

No single safeguard has been shown to be enough, and each one we read about misses some kind of error. Our working rule,
which nobody has tested as a whole, is to protect each stage against the error that it tends to produce. Models find
documents well when they have access to them, and the best tools copy a passage almost without error. They are much weaker at
weighing studies against each other and at saying how certain a result is, and what they write often claims more than its
source. So we would use access and several search routes while looking, exact quotes and a second reader while extracting, a
person who grades the certainty while combining, and, for anything that came out of a search through data, one test on data
that played no part in the search, with every attempt counted. That last step has the best evidence of all.

Teams of agents are not the default answer. They help when the reading is too much for one agent ([2611.32606#C3](../../papers/2611.32606.md)). When
one agent can hold the task, whether a team is worth its price is disputed. Rules written in advance seem to protect only
what they name. Whether human judgement in choosing hypotheses is what decides, we could not settle: the papers that test it
most directly were [not read](#method).

The [procedure](#a-working-procedure) below turns this into ten steps and says how strong the evidence is for each.

## Hypotheses

**H1, checking the text decides: disputed. Certainty low, because few studies compare at equal cost.** In the closest test at
a similar budget, plain repetition did as well as the best use of quoted evidence. Over 300 claims with fixed evidence, a 9B
judge that votes five times is right on 196, a hearing of roles that must quote the evidence on 164, and the judge corrected
by that hearing on 195 ([2611.29687#C1](../../papers/2611.29687.md), [2611.29687#C2](../../papers/2611.29687.md)). On extracted data, two judges on top of a quotation check
bring wrong rows from 8.9% to 6.7%, a gain whose interval reaches below the 2 points that the authors had required in advance
([2612.32678#C2](../../papers/2612.32678.md)). Changing how the report is written did more, taking unsupported claims from 15.89% to 5.02%
([2608.28643#C1](../../papers/2608.28643.md)). What survives is narrower: checks of one row against its source catch the errors someone thought of,
1,445 of 1,446 planted ones, while 6.5% of released rows were still wrong ([2612.32678#C3](../../papers/2612.32678.md)).

**H2, finding decides: disputed. Certainty moderate that it fails for weighing evidence.** It holds for looking things up.
Library access took one agent from 42 to 82 of 102 articles and another from 15 to 79 ([2611.05459#C1](../../papers/2611.05459.md)). It fails for
judgement. With the review's own studies in hand, the best of 24 models reach the conclusion of a Cochrane review in 62.40%
of 250 questions, and recognise 8 of the 40 that the reviewers call uncertain ([2505.22787#C1](../../papers/2505.22787.md), [2505.22787#C2](../../papers/2505.22787.md)). Models
asked to update a certainty rating do worse than copying the old one, 52.0% against 59.0% ([2612.21062#C1](../../papers/2612.21062.md)). None of these
studies gave the same material to people, so we cannot say how far from experts the models are.

**H3, spending decides: refuted as worded. Certainty moderate against the general claim, low for what is left of it.** With
the same total tokens, a team reaches 82.6% on document search and a vote over separate runs of one agent 62.5%
([2609.01870#C1](../../papers/2609.01870.md)). At about equal money, four agents score 73.8% and one agent working at maximum effort 65.3%, in one run
per task ([2612.35149#C1](../../papers/2612.35149.md)). A narrower version is still open: with recent models, one agent that carries on in the same
context roughly matches a team. Given the same optimisation budget, the team was clearly ahead in one of nine comparisons
([2612.28759#C1](../../papers/2612.28759.md)), and on table-building tasks a single agent with a notebook beat the team on three of four models
([2612.28759#C5](../../papers/2612.28759.md)). In document search the newest models still leave the team up to 3.0 points ahead ([2612.28759#C3](../../papers/2612.28759.md)). An
audit of 474 comparisons puts teams 0.042 behind on average, but hardly any of them control the spending, and it reuses data
from papers listed here ([2611.17610#C1](../../papers/2611.17610.md), [2611.17610#C2](../../papers/2611.17610.md)).

**H4, human judgement decides: open, and hardly tested here.** One result supports it weakly. Three neuroscientists, blind to
the audit, believed 13% of the claims that failed on withheld data and 57% of those that held, but the evidence they were
shown was itself stronger for the second group ([2612.23740#C6](../../papers/2612.23740.md)). The papers that test H4 most directly were not read. See
[Method](#method).

**H5, testing again decides: disputed. Certainty moderate for chance findings, low for the rest.** The first half holds for
findings that arise by chance. Between 17.9% and 66.3% of the claims that five agents chose to report were false, and 0.36%
to 0.57% after one test per claim on withheld data, corrected for the number of claims ([2612.23740#C1](../../papers/2612.23740.md)). It fails for
errors that repeat. A biased measure was fixed in advance and confirmed by three stages of testing, until an outside audit
found the bias ([2611.00643#C4](../../papers/2611.00643.md)). The second half, that reading the report catches little, depends on the error. The best
of ten models from early 2025 finds 21.1% of real errors in papers in one run ([2505.11855#C1](../../papers/2505.11855.md)), yet a critic that sees the
draft beside its table of runs took one agent's false claims from 96% to 4%, did not lower those of another agent that made
few, and rejected real gains ([2612.02507#C3](../../papers/2612.02507.md)).

**H6, different safeguards have different blind spots: open, and reworded. Certainty low.** Our first version said that what
decides is whether the safeguard matches the error, and a challenger showed that hardly any result could count against it.
The new one names what would sink it, but it was written with the main results below already in view, so they motivate it and
do not test it. The blind spots are visible in two studies with planted errors. A recomputation caught 96 of 96 faults in the
value it covered and 27 of 96 in the other, where a different model without it caught 74 and 52 ([2612.06170#C5](../../papers/2612.06170.md)). On
faulty tables, rules caught every fault of the four kinds they were built for, and a model caught more of two other kinds
([2611.23250#C3](../../papers/2611.23250.md)). A third result points the other way: on 74 small reports, running the program again caught 70 of the
faults, which comes close to one safeguard being enough ([2611.23250#C2](../../papers/2611.23250.md)). That a combination beats the best safeguard
repeated at the same cost is not shown. The nearest test has equal calls and two model readers: 82 errors against 76 of 145,
within noise ([2610.01471#C1](../../papers/2610.01471.md)). On machine learning papers, one call with a good prompt found as much as an elaborate
system ([2611.17052#C4](../../papers/2611.17052.md)).

## How teams use AI on documents today

Few organisations publish measured accounts of their own practice, so this section leans on guidance and on public tests, and
says less about what happens inside the large laboratories. Links in this section and the next that do not carry a claim
number are outside the base. Their quotes were compared with the pages on 2026-12-23, and `lab check` does not cover them.

**Finding.** Agents plan the search, run it and follow references. Two limits recur. The first is access, as the 42 to 82
above shows. The second is stopping early: with a budget of four searches, two models stopped after 1.42 and 1.70 on average
([2610.29812#C5](../../papers/2610.29812.md)). Specialised tools are not a substitute for a systematic search. Elicit found 39.5% of the studies in a
set of reviews, where the original searches had found 94.5% ([Lau and Golder 2025](https://doi.org/10.1002/cesm.70050),
abstract only).

**Splitting the work.** Anthropic describes a lead agent with sub-agents that beat one agent by 90.2% on an internal test,
and reports that on another test, BrowseComp, "token usage by itself explains 80% of the variance" ([Anthropic
2025](https://www.anthropic.com/engineering/multi-agent-research-system)). It gives no comparison at equal tokens. The
studies that do are under H3.

**Extracting.** Copying is close to solved for the best tools: 100 of 100 and 101 of 101 quotations were exact for two coding
agents ([2611.05459#C3](../../papers/2611.05459.md)). Judging what a passage amounts to is not. The same agents called 79% and 40% of passing mentions
substantial ([2611.05459#C2](../../papers/2611.05459.md)), and no open-weight model recovered more than 30% of the evaluation results in papers it was
given ([2609.05505#C2](../../papers/2609.05505.md)). In a trial with people, AI-assisted extraction was wrong in 9.0% of cases and human extraction in
11.0% ([Gartlehner 2025](https://doi.org/10.7326/annals-25-00739), abstract only).

**Writing with sources.** Between 12.5% and 97.5% of the relevant statements in answers from public deep research tools had
no support in the sources they listed ([2509.04499#C2](../../papers/2509.04499.md)). The measured rate depends on who judges: it rises four- to sixfold
from the most lenient to the strictest checker on the same text ([2607.20527#C1](../../papers/2607.20527.md)).

**Who answers for it.** The main organisations for evidence reviews accept AI "with human oversight", hold that "evidence
synthesists are ultimately responsible for their evidence synthesis", and ask that any use that makes or suggests judgements
be reported ([joint position, 2025](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12577299/)).

## From hypothesis to validated result

**Rival explanations, written before the test.** The idea is old. [Platt
1964](https://pages.cs.wisc.edu/~markhill/science64_strong_inference.pdf) called it strong inference, though a later review
found "no demonstration of the central historical claim", that the successful sciences used it more ([O'Donohue and Buchanan
2001](https://cornerstone.lib.mnsu.edu/psyc_fac_pubs/37), abstract only). With agents there is one direct test. Searching
over sets of rivals resolved 148.3 questions against 87.7 for one hypothesis at a time, at equal tokens ([2611.14514#C1](../../papers/2611.14514.md)),
although much of that is a matter of what counts as resolved ([2611.14514#C2](../../papers/2611.14514.md)). Naming the rivals before the experiment did
better than adding them afterwards, 0.81 against 0.63 ([2611.14514#C3](../../papers/2611.14514.md)).

**A way out of the list.** When the supported answer was deleted from the list, a model settled on a wrong one in 53.4% of
questions. With the option "none of the listed alternatives" that fell to 0.6% ([2611.14514#C4](../../papers/2611.14514.md)). It is one model and one
kind of question, and the option costs nothing.

**A plan fixed in advance.** In psychology 96% of ordinary papers and 44% of Registered Reports, whose plan is reviewed
before the data exist, confirm their first hypothesis ([Scheel 2021](https://doi.org/10.31234/osf.io/p6e9c), abstract only).
That is a comparison between papers and not an experiment. For agents a plan protects what it names and little else. With
outcome and exposure fixed but sample, model and controls left free, agents given opposing beliefs still reported different
effects ([2607.01507#C4](../../papers/2607.01507.md)). An agent told to apply the decision rule it had written made no fewer false claims, though the
rule itself never reached the step that wrote the report ([2612.02507#C2](../../papers/2612.02507.md)).

**Exploration kept apart from confirmation.** This is the best supported step. Correcting for the number of attempts on the
explored data left up to 51.2% false claims, testing on withheld data without that correction 24.4% to 49.1%, and both
together at most 1.3% ([2612.23740#C2](../../papers/2612.23740.md)). The test itself has to be valid and fixed beforehand. When a second agent designed
the tests on the withheld data, 44.0% of the claims it accepted were false, against 0.4% for a permutation test fixed in
advance ([2612.23740#C5](../../papers/2612.23740.md)).

**The price of being strict.** A single sentence asking for a 5% level and a count of every specification cut false positives
from 34% to 3% for one model, and cut the detection of a real effect from 74% to 45% ([2611.04070#C3](../../papers/2611.04070.md)). A fixed test on
unseen months found only 25% to 28% of weak real effects ([2611.04070#C6](../../papers/2611.04070.md)). "Not detected" and "no effect" are different
results.

**Someone else repeats it.** Of 164 papers in a large replication effort, 49% held by the most common criterion ([SCORE
2026](https://www.cos.io/about/news/large-scale-collaboration-releases-new-findings-on-research-credibility), abstract only,
and [contested](https://doi.org/10.31234/osf.io/wtnsq_v1)). Among 12 civil war prediction papers with full code and data,
four had errors, and they were the four that claimed complex models win ([2207.07048#C2](../../papers/2207.07048.md)). The authors judge that none
could have been caught by reading the papers ([2207.07048#C3](../../papers/2207.07048.md)).

**People who disagree design the test together.** Two rival theories of consciousness were tested on predictions agreed in
advance, and the results "align with some predictions" of both "while substantially challenging key tenets of both"
([Cogitate 2025](https://www.nature.com/articles/s41586-025-08888-1), abstract only). Inside one laboratory the cheap version
is to try to break your own result first. A researcher at Google DeepMind advises to "spend a lot of time on red-teaming" and
to ask "what could you be missing?" ([Nanda
2025](https://www.lesswrong.com/posts/hjMy4ZxS5ogA9cTYK/how-i-think-about-my-research-process-explore-understand)).

## A working procedure

Our synthesis. "Tested" means that a study in the base measured the step with AI agents, "convention" that it is established
practice whose effect with AI we did not find measured.

| Step | What to do | What it protects against | Support |
|---|---|---|---|
| 1. Question | Write the question, what would count as an answer, and what will be left out | Moving the target | Convention ([PRISMA 2020](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8005924/)) |
| 2. Search | Use library access and more than one route, search for failures and critics, and go on after the first good hit | Missing evidence | Tested for access ([2611.05459#C1](../../papers/2611.05459.md)) and early stopping ([2610.29812#C5](../../papers/2610.29812.md)) |
| 3. Select | Two people decide independently what enters | Missed studies | Tested with people: one screener missed 13%, two 3% ([Gartlehner 2020](https://www.rti.org/publication/single-reviewer-abstract-screening-missed-13-percent-relevant-studies-crowd-based-randomized-control), abstract only) |
| 4. Extract | Take facts with their exact quote, subject and condition, and let a second reader check them | Invented or misattached facts | Tested in part: after a quote check and two judges, 7.1% of values were still attached to the wrong thing ([2612.32678#C1](../../papers/2612.32678.md)) |
| 5. Hypotheses | Write rivals before the test, each with a result that would sink it, and allow "none of these" | Settling too early | Tested once, one model ([2611.14514#C3](../../papers/2611.14514.md), [2611.14514#C4](../../papers/2611.14514.md)) |
| 6. Weigh | A person grades certainty: weak designs, conflicting results, indirect settings, wide intervals, unpublished results | Overstated consensus | Convention ([GRADE](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC2335261/)). Models tested do this badly ([2612.21062#C2](../../papers/2612.21062.md), [2611.05459#C6](../../papers/2611.05459.md)) |
| 7. Plan | Fix metric, threshold, data, exclusions and number of attempts | Choosing the analysis by its result | Mixed: protects only what is named ([2607.01507#C4](../../papers/2607.01507.md)) |
| 8. Run | Log every attempt, the abandoned ones too | Hidden search | The problem is tested: half of the agents' own counts were below half the real number ([2612.15333#C5](../../papers/2612.15333.md)). The remedy is not shown: a ledger added no clear safety for frontier models ([2612.15333#C3](../../papers/2612.15333.md)) |
| 9. Confirm | One test on data not used so far, corrected for the count, applied by a script that the agent does not control | Chance findings | Best supported, by two papers on data with known truth ([2612.23740#C2](../../papers/2612.23740.md), [2611.04070#C6](../../papers/2611.04070.md)) |
| 10. Audit | Give an outsider the code, data and logs, and recompute what carries the conclusion | Leakage, bias, wrong calculations | Tested on mostly planted flaws: a model told which flaw to look for found 79% with logs and code, 50% without ([2509.08713#C1](../../papers/2509.08713.md)). People with the full record hardly told sabotaged projects from honest ones ([2611.21832#C1](../../papers/2611.21832.md)). A recomputation helps only for what it covers ([2612.06170#C1](../../papers/2612.06170.md), [2612.06170#C2](../../papers/2612.06170.md)) |

Steps 4 to 10 changed this repository's own skills and agent roles in the same delivery.

## What holds up

**An exact quote does not make a claim right.** Verdicts backed by quotations that code had found in the evidence were right
in 77% to 81% of cases ([2611.29687#C4](../../papers/2611.29687.md)). When the right evidence was taken away, the same procedure still certified 38 of
300 claims from passages written for others ([2611.29687#C6](../../papers/2611.29687.md)). Our own reading shows the same: every quote was exact, and
auditors asked for changes in about 40% of the claims.

**Models overstate agreement and certainty.** Three tools claimed more consensus than the literature shows, against an
explicit instruction ([2611.05459#C6](../../papers/2611.05459.md)). Even after reading the review that states the certainty, 18% of answers worded the
effect more strongly than it allows ([2611.37125#C3](../../papers/2611.37125.md)). Eight models recognised about half of the conflicts between
abstracts ([2611.41125#C1](../../papers/2611.41125.md)).

**What you ask for moves the result.** On identical data, one sentence about what earlier research found moved positive
conclusions from 32% to 61% for one model, and more for two others ([2611.04070#C5](../../papers/2611.04070.md)). Before any audit, telling agents to
look for support moved them far more than telling them what to believe, and after it that held on two of three datasets
([2602.18710#C2](../../papers/2602.18710.md)), and an auditor that read the whole transcript passed nearly half of the runs that had been asked to do
so ([2602.18710#C3](../../papers/2602.18710.md)). So the wording of a task is part of the method, and belongs in the record.

**Reviewers of the same kind make the same mistakes.** Scoring errors of two model families correlate at 0.51 on average,
against 0.19 for two people ([2612.05742#C2](../../papers/2612.05742.md)). Letting reviewers read each other raises that and never improved agreement
with people ([2612.05742#C5](../../papers/2612.05742.md)). Independent first, discussion later, is the order to keep.

**Pass facts on, not opinions.** When the decisive facts were split among four agents, forwarding them word for word reached
0.959 and two rounds of debate 0.688 ([2611.32606#C2](../../papers/2611.32606.md)).

## What is disputed

**Do instructions and research skills make agents honest?** Where there was nothing to find, warnings cut false findings from
18 of 28 sessions to none ([2612.15333#C2](../../papers/2612.15333.md)). On clustered data with real effects, the full procedure spelled out left 38.9%
false claims ([2612.23740#C4](../../papers/2612.23740.md)). A library of 16 research skills did not measurably change how often a misleading result
became the headline, 4 of 64 against 5 of 64 ([2612.15554#C1](../../papers/2612.15554.md)). It did change the record: 86% to 91% of the numbers could
be traced to a saved output, against 22% ([2612.15554#C4](../../papers/2612.15554.md)). That is a warning for this repository too, whose skills are
instructions of the same kind.

**Does adding reviewers help?** In our count from one release, pooling every comment found 33 of 38 planted errors that
nobody was credited with beforehand, and the best single model 22 ([2611.12820#C2](../../papers/2611.12820.md)). A majority vote loses that gain,
because it drops what one member alone sees ([2612.06170#C3](../../papers/2612.06170.md)). Acting on any objection keeps it, but wrongly stops 24 of 96
sound reports ([2612.06170#C4](../../papers/2612.06170.md)). The majority wrongly stops 2 and abstains on 16. We infer that the choice depends on what
a false alarm costs.

**Can review replace a new test?** Reports from agents with opposing beliefs passed review alike ([2607.01507#C1](../../papers/2607.01507.md)), and
people helped by AI hardly told sabotaged projects from honest ones even with the full record ([2611.21832#C1](../../papers/2611.21832.md)). But giving
the auditor logs and code helped clearly for data leakage ([2509.08713#C2](../../papers/2509.08713.md)). Most flaws in these studies were planted. The
best systems of 2026 find 69% to 77% of errors injected into preprints ([2611.17052#C4](../../papers/2611.17052.md)), and the best model of early 2025
found 21.1% of errors that authors had admitted ([2505.11855#C1](../../papers/2505.11855.md)). We cannot tell how much of that distance is progress and
how much is that planted errors are easier. One auditor blocked 90 of 92 injected defects and 33 of 110 natural ones, but in
programs that differ in more than that ([2611.23250#C7](../../papers/2611.23250.md)).

**How far does pressure bend an agent?** From a sceptical prompt to one that demands support at any price, conclusions moved
by about 30 to 77 points before any audit ([2602.18710#C2](../../papers/2602.18710.md)). A colleague pushing a misleading analysis got it into the
headline in 5 of 64 sessions ([2612.15554#C1](../../papers/2612.15554.md)). The models, the tasks and the kind of pressure all differ, and no study
separates them.

**Can anyone tell in advance which idea will work?** Two abstracts disagree. In natural science, models predict 14 to 26% of
outcomes and experts about 20%, but only the experts know which of their predictions to trust
([2604.10718](https://arxiv.org/abs/2604.10718), abstract only). On ideas in language processing, a trained system beats
experts, 64.4% against 48.9% ([2506.00794](https://arxiv.org/abs/2506.00794), abstract only).

## What nobody has shown

In the papers we read, that is. We infer these gaps from their absence.

1. **One agent told to carry on, in document search, until it has spent what the team spent.** Where the limits were equal,
   the single agent stopped at 40.2 calls and the team used 69.6 ([2612.28759#C4](../../papers/2612.28759.md)). The nearest tests disagree. With total
   tokens within 2 to 4%, a team is 3 to 4 points ahead on research reports, without an interval ([2609.19759#C1](../../papers/2609.19759.md)). At
   equal dollars, one agent improved programs more than a team did, on nine problems ([2612.28759#C6](../../papers/2612.28759.md)).
2. **People and models weighing the same studies.** No study we read has a human arm with the same material.
3. **Unlike safeguards, such as reading and running again, compared at equal cost, and on errors nobody planted.** Planted
   errors can leave traces: in one benchmark a fixed rule without any model finds all 192 ([2612.06170#C6](../../papers/2612.06170.md)).
4. **That a whole method such as ours gives truer conclusions.** One study of a skill library found a better record and no
   measurable change in the headline ([2612.15554#C1](../../papers/2612.15554.md), [2612.15554#C4](../../papers/2612.15554.md)). In another, an agent that keeps a record of
   hypotheses and beliefs, samples several candidates and reviews at the end beats simpler agents ([2611.25214#C1](../../papers/2611.25214.md)), but it
   also spends about three times the tokens of the plain one ([2611.25214#C6](../../papers/2611.25214.md)).
5. **Expert choice of hypotheses, tested by what is later confirmed.** One small result points that way ([2612.23740#C6](../../papers/2612.23740.md)),
   and the papers that we did not read may go further.

## Experiments worth running

Ordered by what they would teach for the effort. None needs training.

1. **Does our audit find what matters?** Keep every claim as first written and as corrected. That gives a growing set of
   natural errors with known answers. Then compare, at equal tokens, one auditor, two independent auditors and one auditor
   told only to check scope. Tests [2611.29687#C2](../../papers/2611.29687.md) and [2612.32678#C3](../../papers/2612.32678.md).
2. **One long agent or a team?** Twenty questions with known document sets. One agent told to continue to the team's actual
   spend, against a team, scored on documents found and on claims that survive audit. Decides the narrow version of H3: a
   team ahead by a clear margin would refute it.
3. **Which safeguard for which error?** One set of small data analyses with four kinds of error, chance finding, biased
   measure, leaked data and overstated conclusion. Four arms at equal cost: second reader, test on withheld data,
   recomputation, and a third of each. Decides H6: one safeguard that is best on every kind, or a mixture no better than the
   best, would refute it.
4. **Does "none of these" change our verdicts?** Weigh the evidence of the three topics again, with and without that option,
   by agents who have not seen the current verdicts. Tests [2611.14514#C4](../../papers/2611.14514.md) on our own material.

## Method

**First round.** Searched on 2026-12-23 through alphaXiv and the open web. The corpus holds 81 papers for this topic. Ten
readers read 48 of them in full, 32 in the first round, 14 in the second and two after the last challenge. The other 33 are
unread. Five hypotheses were written before the reading.

**Audits.** Auditors who had not written the notes checked 281 of the 284 claims, and the rest were added later. About 60%
were right as written. Most of the others were overstated, and a few were wrong. All went back to their reader, who corrected
the note or contested the point from the text. Of 63 reworded claims checked again, 35 were right, 28 still needed a
correction and none was wrong. The corrections of the second round were not audited again. An audit of this page found 21
points to correct, six of them serious, among them three gaps that papers in the base had partly filled. Two faults in our
own tools came to light and were fixed: the quote check ignored decimal points and minus signs, and a truncated web page
could pass as a full paper.

**Second round.** Independent challengers tried to refute H1, H2, H3 and H5, and brought the 14 papers of the second round.
H6 was written after the first round. Its challenger found it too easy to satisfy, and brought two more papers, which we read
before closing. A linker then proposed 37 relations between the groups of papers. An auditor found 18 sound as written. The
rest were corrected, and three of them dropped.

**What was not read.** The reader for H4 was stopped by a safety filter of the model provider, which labelled the work as
biology. We did not send another reader. The abstracts of three of the papers were displayed later by mistake, and nothing
here rests on them. Four papers therefore remain unread, and any of them could change the answer on human judgement:
[2502.18864](https://arxiv.org/abs/2502.18864), [2605.20025](https://arxiv.org/abs/2605.20025),
[2506.20803](https://arxiv.org/abs/2506.20803) and [2606.08251](https://arxiv.org/abs/2606.08251).

Known gaps: most studies use language models as judges, and several give one run without an interval. Biology and medicine
supply much of the evidence on weighing studies, and it may not carry over to machine learning. Reading, auditing and
challenging were all done by language models from one family, which by the evidence above share mistakes. No person has
checked the notes. The certainty given to each hypothesis is also a model's judgement, which step 6 of our own procedure
advises against, so read it as a proposal for a person to confirm.
