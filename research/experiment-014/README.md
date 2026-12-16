# Experiment 014 — human citation verification protocol (archive)

**Archived design, not an active deliverable.** This protocol was not executed and is outside the scope of the retrospective research release. The original design is preserved below for research provenance.

Prespecified on 15 December 2026, after observing aggregate feasibility only. No model scores, human assessments or external validation have been obtained. This stage measures citation-to-publication agreement, not clinical seriousness adjudication.

## Sample and acceptance rule

Select 150 distinct candidate publications from the reconstructed 1,238-article provisional frame by ascending SHA-256 of `safetylens-citation-review-v1:` plus the PMID (lexical tie break). This fixed sample is label-blind. For each sampled article, present **all** associated within-quarter reference strings with bibliographic title, author list, journal, reported year fields and DOI/PMID. Do not present report identifiers, seriousness codes, patient data fields, case narratives, predicted scores or article labels. Free-text source references can themselves contain sensitive information; inspect for such content and resolve privacy/ethics and access requirements before exposing them to reviewers. Never upload the packet or raw references to GitHub, ChatGPT or a public service.

Two independent human reviewers with suitable biomedical literature/search expertise each classify an article as `confirmed` only when every associated reference unambiguously identifies the retrieved publication; `incorrect` if any reference identifies a different publication; `uncertain` if any is ambiguous, incomplete, inaccessible, or otherwise unverifiable and none is demonstrably incorrect. Reviewers work independently, blinded to provisional labels and each other's decisions. A deterministic article-level sample avoids treating multiple links to one publication as independent Bernoulli observations. Report exact agreement, each reviewer's confirmation fraction, and the conservative fraction both confirmed with a descriptive Wilson 95% interval (unresolved or discordant items count as not jointly confirmed; finite population correction omitted). No automated annotation and no overriding disagreement with an LLM.

**Predefined gate:** all 150 articles reviewed independently by both humans; lower Wilson bound of jointly confirmed fraction >=0.95. At least 148/150 joint confirmations are needed (check from the calculator). This is a proposed stringent linkage gate, not a regulatory standard or evidence of label correctness. If failed, document errors, revise linkage rules before drawing a fresh separately specified sample; do not repeatedly resample to obtain a pass. A pass does not validate non-serious labels or authorize scoring.

## Local-only workflow

Before running, obtain approval for local processing and human access, and ensure the working data directory is encrypted, access-restricted and not synced to cloud storage. The script re-fetches public sources and re-runs the previous aggregate checks, then creates `data/citation_review/` (ignored by Git; permissions restricted). Because the original live metadata are not archived individually, aggregate agreement alone cannot establish identical candidate identities. A private packet digest binds subsequent decisions to that specific locally reconstructed sample. Do not move the packet to any other directory or upload it. Delete it in accordance with approved retention rules.

From the repository root:
```bash
python -m pip install -r requirements-calibration.txt
python -m pytest -q tests/test_citation_review.py
python citation_review.py prepare --acknowledge-approved-local-review
```

The restricted local directory contains `evidence.json` (reference strings and public bibliographic metadata, no case IDs or labels), and two blank CSV decision sheets. Each reviewer fills only `decision` with one of the three allowed words in their own sheet. Then:
```bash
python citation_review.py summarize --confirm-two-independent-human-reviews
```

This prints only aggregate agreement and gate statistics. It cannot verify reviewer identity, independence or competence; the confirmation must be truthful. No workflow downloads or writes private review packets in CI. The blank forms are not completed human annotations. The automated tests use synthetic fixtures only.

## Beyond this review

A fixed multi-quarter reporting/label-maturation window, broader case-version and deletion/merge reconciliation, checks for publication availability and negative-label ascertainment, legal/ethics review, and locked evaluation precision criteria are still required. At the current provisional positive count of 1,087, a simple binomial approximation near 95% recall gives a 95% half-width around 1.3 percentage points, ignoring clustering and label error; this is planning arithmetic only. A group-aware precision design and independent outcome verification must precede evaluation. No performance result is inferred from this calculation.
