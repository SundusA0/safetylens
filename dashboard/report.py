"""Deterministic report derived solely from the read-only evidence projection."""
def markdown_report(d):
    c=d['cohort'];b=d['baseline'];k=d['calibration']
    lines=['# SafetyLens — research evidence summary','',
           '**Research only. No independent external validation. Every publication requires qualified human review.**','',
           '## Cohort',f"- Publications: {c['articles']:,}",f"- Historical report links: {c['report_links']:,}",f"- Serious-linked articles: {c['positive']:,} ({c['positive']/c['articles']:.2%})",
           f"- Source revision: {c['revision']}",'','## Frozen original test (Experiment 001)',
           f"{b['stage']}; n={b['n']:,}. ROC-AUC {b['auc']:.4f}; AP {b['ap']:.4f}; prevalence-only AP {b['baseline_ap']:.4f}.",
           '', '| Nominal recall | Observed recall | Priority queue |','|---|---:|---:|']
    for target,v in b['operating'].items():
        lines.append(f"| {float(target):.0%} | {v['recall']:.2%} | {v['queue_fraction']:.2%} |")
    lines+=['','## Exploratory model comparison (Experiment 003)',d['comparison']['stage']+'. '+d['comparison']['repeatability'],'',
            '| Model | ROC-AUC | Non-serious AP | Brier | Queue at retrospective 95% recall |','|---|---:|---:|---:|---:|']
    for m in d['comparison']['models']:
        br='N/A' if m['brier'] is None else f"{m['brier']:.4f}"
        lines.append(f"| {m['name']} | {m['auc']:.4f} | {m['ap_non_serious']:.4f} | {br} | {m['queue95']:.2%} |")
    lines+=['','## Exploratory calibration (Experiment 004)',k['stage']+f"; n={k['n']:,}; {k['bootstrap_replicates']:,} conditional bootstrap replicates.",'',
            '| Model | Nominal recall | Observed recall (95% CI) | Queue (95% CI) | Brier |','|---|---:|---:|---:|---:|']
    for m in k['models']:
        for t,v in m['operating'].items():
            r=v['recall_ci'];q=v['queue_fraction_ci']
            lines.append(f"| {m['name']} | {float(t):.0%} | {v['recall']:.2%} ({r[0]:.2%}–{r[1]:.2%}) | {v['queue_fraction']:.2%} ({q[0]:.2%}–{q[1]:.2%}) | {m['brier']:.4f} |")
    lines+=['','## Data integrity']+[f"- {key.replace('_',' ')}: {value}" for key,value in d['integrity'].items()]
    lines+=['','## Limitations']+['- '+v for v in d['limitations']]
    lines+=['','## Outstanding work']+[f'- {key}: {v}' for key,v in d['status'].items()]
    lines+=['','## Archived sources']+[f"- {v['path']} — SHA-256 {v['sha256']}" for v in d['provenance']]
    return '\n'.join(lines)+'\n'
