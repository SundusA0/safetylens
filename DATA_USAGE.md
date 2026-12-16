# Data provenance and release boundaries

SafetyLens uses the BioDEX raw resource at the revision recorded in research/experiment-001/audit.json. The upstream authors describe mixed provenance: MEDLINE metadata/abstracts, FDA FAERS reports and PubMed Central Open Access full text. Individual full-text licenses vary, including noncommercial restrictions.

- BioDEX data license: https://github.com/KarelDO/BioDEX#data-license
- Dataset source: https://huggingface.co/datasets/BioDEX/raw_dataset
- NLM terms: https://www.nlm.nih.gov/databases/download/terms_and_conditions.html
- NLM copyright: https://www.nlm.nih.gov/databases/download.html
- FDA source terms: https://open.fda.gov/license/

The separate screening study uses published Cohen et al. drug-class abstract-screening decisions and the ASReview bibliographic reconstruction, with a pinned BiomedBERT checkpoint. Source links, hashes, citation and reuse boundaries are documented in [Experiment 015](research/experiment-015/README.md). No source texts, identifiers, checkpoint or embeddings are redistributed.

Courtesy of the U.S. National Library of Medicine. This research does not imply NLM endorsement and does not reflect the most current or accurate data available from NLM.

The prototype uses title and abstract features, not full-text features, and historical report seriousness labels. Source files and generated SQLite/Parquet files remain local to the authorized research environment or ephemeral CI runner; only specified aggregate outputs are archived. No raw articles, individual reports, report identifiers, patient-level records or learned model weights are intended for public redistribution. Public availability of upstream data does not imply unrestricted redistribution, commercial rights or absence of privacy risk.

The local warehouse's article/report identifiers are not anonymized merely because patient narratives are omitted. The dashboard presents aggregate retrospective findings, not individual scores. Sparse counts, aggregate disclosure risks, applicable licensing and ethics requirements require owner review before any public release.

Code is provided for review and reproducibility. A reuse license is intentionally deferred pending review of code rights and the separate upstream data terms; technical inspection remains possible. This does not grant a source-code reuse or redistribution license. Third-party packages retain their own licenses. This is a research provenance record, not legal advice.
