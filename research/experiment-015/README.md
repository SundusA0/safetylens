# Experiment 015 — independent literature-screening task (v2 research branch)

**Question:** Can a lower-prevalence, previously human-screened drug-class review provide a more representative queue experiment than a report-linked-only corpus? Does a fixed biomedical transformer representation improve a lightweight linear classifier?

This is a **different endpoint and a single historical review**, not external validation of SafetyLens's frozen serious-report classifier. It uses the Cohen et al. 2006 AtypicalAntipsychotics systematic review, selected before model scoring for its documented human abstract decisions and reasonable number of inclusions. The positive class is inclusion at abstract triage, not serious adverse event, drug causality, ICSR status, or regulatory reportability. A negative is an excluded citation in this particular review, not a medically irrelevant or safe article in general. The sources and human annotations are separate from BioDEX, but publication-level overlap with BioDEX was not checked; no BioDEX-trained model is evaluated on this cohort.

Protocol fixed before model scoring: use all available title/abstract features, train through 2000, validate on 2001, evaluate on 2002–2003. Exclude missing-date/no-text rows and all cross-period duplicate components; duplicate screening is heuristic, not exhaustive. Use the original gold standard file to independently reconcile both abstract and final-review labels with the bibliographic CSV. Compare prior-only, TF-IDF logistic (C=1), and, if obtainable, frozen BiomedBERT (previously PubMedBERT) mean-pooled embeddings with logistic regression (C=1). No hyperparameter search or fine-tuning, and no use of BioDEX test predictions. BiomedBERT uses maximum 256 tokens; report truncation. Its pretrained texts may include these older abstracts; this is not a clean pretraining-held-out evaluation.

Validation thresholds target 95% and 99% recall, including score ties. Evaluate fixed thresholds on the later period with ROC-AUC/AP/Brier, recall, queue share, confusion counts, analytical random-order baseline, descriptive Wilson recall intervals (independence approximation), and error slices. Review minutes are scenarios assuming two minutes per article; all articles still require review. No labor savings, workflow effects or clinical validation are measured. Error slices describe human-coded exclusion reasons and abstract length, not causal explanations. Publish aggregates only; omit slices with fewer than ten records.

Sources:
- Cohen AM, Hersh WR, Peterson K, Yen PY. *Reducing Workload in Systematic Review Preparation Using Automated Citation Classification*. JAMIA (2006). https://doi.org/10.1197/jamia.M1929
- Original human decisions/codebook: https://dmice.ohsu.edu/cohenaa/systematic-drug-class-review-data.html
- ASReview public bibliographic reconstruction: https://github.com/asreview/systematic-review-datasets/tree/metadata-v1-final
- BiomedBERT model card and MIT checkpoint: https://huggingface.co/microsoft/BiomedNLP-BiomedBERT-base-uncased-abstract-fulltext
- NLM source terms: https://www.nlm.nih.gov/databases/download/terms_and_conditions.html

No source redistribution. Retrieved public MEDLINE metadata may differ from the original study. Upstream rights and publication requirements still apply; the only published outputs are aggregate metrics and original code.

**Completed:** [observed findings](findings.md) · [baseline aggregates](baseline.json) · [PubMedBERT comparison aggregates](transformer.json).

## Reproduce (separate Python environment)

The dataset hash and the independent annotation-file hash are enforced by the script. Download locally, not into Git history. Public bibliographic records are still subject to upstream terms; review data rights before rerunning.

```bash
python3.12 -m venv .venv-v2
source .venv-v2/bin/activate
pip install -r requirements-screening.txt
mkdir -p data/v2
chmod 700 data data/v2
curl -fL 'https://raw.githubusercontent.com/asreview/systematic-review-datasets/38b35218e4d0f99621cec5a8a25a0147bb88c654/datasets/Cohen_2006/output/online/AtypicalAntipsychotics.csv' -o data/v2/antipsychotics.csv
curl -fL 'https://dmice.ohsu.edu/cohenaa/epc-ir-data/epc-ir.clean.tsv' -o data/v2/cohen-gold.tsv
python screening_study.py
python -m pytest -q tests/test_screening_study.py
```

Optional CPU transformer comparison (same study, same split; isolated environment; approximately 421 MB checkpoint). Pin the exact checkpoint revision and verify all four model/tokenizer inputs against the manifest in the script:

```bash
pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
pip install transformers==4.52.4 huggingface-hub==0.36.2
mkdir -p data/v2/biomedbert
url='https://huggingface.co/microsoft/BiomedNLP-BiomedBERT-base-uncased-abstract-fulltext/resolve/e1354b7a3a09615f6aba48dfad4b7a613eef7062'
for f in config.json tokenizer_config.json vocab.txt pytorch_model.bin; do
  curl -fL "$url/$f" -o "data/v2/biomedbert/$f" || exit 1
done
OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false python screening_study.py --encoder
```

The checkpoint is a published pretrained model, not trained by SafetyLens. No individual score, abstract, embedding, model weight or PMID is archived. The linear-model explanation helper is local and reconstructs the fitted classifier logit as the sum of token contributions and intercept; it is not a clinical explanation.
