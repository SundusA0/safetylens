"""Aggregate-only post-BioDEX citation availability pilot. No scoring."""
import argparse
import hashlib
import json
import re
import shutil
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

URL='https://fis.fda.gov/content/Exports/faers_xml_2024q2.zip'
MARKER=re.compile(r'\bPMID\s*[:#]?\s*([1-9]\d{0,8})(?!\d)',re.I)
LINK=re.compile(r'(?:https?://)?pubmed\.ncbi\.nlm\.nih\.gov/([1-9]\d{0,8})(?!\d)(?=/|[?#\s.,;)]|$)',re.I)
OLD_LINK=re.compile(r'(?:https?://)?(?:www\.)?ncbi\.nlm\.nih\.gov/pubmed/([1-9]\d{0,8})(?!\d)(?=/|[?#\s.,;)]|$)',re.I)

def tag(e):return e.tag.rsplit('}',1)[-1].lower()
def direct(e,name):
    return [(c.text or '').strip() for c in e if tag(c)==name]
def explicit_ids(ref):
    return set(MARKER.findall(ref))|set(LINK.findall(ref))|set(OLD_LINK.findall(ref))
def code(values):
    v=set(values)
    return next(iter(v)) if len(v)==1 and v<= {'1','2'} else 'unknown'

def stream_reports(fp):
    stack=[]
    for event,e in ET.iterparse(fp,events=('start','end')):
        if event=='start':
            stack.append(e);continue
        if tag(e)=='safetyreport':
            refs=[]
            for child in e:
                if tag(child)=='primarysource':
                    refs.extend(''.join(x.itertext()).strip() for x in child if tag(x)=='literaturereference')
            yield direct(e,'safetyreportid'),direct(e,'serious'),refs
            if len(stack)>1:stack[-2].remove(e)
            e.clear()
        stack.pop()

def audit_archive(archive):
    counts=Counter();all_pmids=set();single_pmids=set();candidate_cases=set();single_codes=Counter()
    with zipfile.ZipFile(archive) as z:
        members=[m for m in z.infolist() if not m.is_dir() and m.filename.lower().endswith('.xml')]
        if not members:raise ValueError('No XML members')
        if sum(m.file_size for m in members)>6*1024**3:raise ValueError('XML exceeds pilot size bound')
        for member in members:
            with z.open(member) as fp:
                for report_ids,flags,refs in stream_reports(fp):
                    counts['report_records']+=1
                    status=code(flags);counts['seriousness_'+status]+=1
                    refs=[s for s in refs if s]
                    if not refs:continue
                    counts['records_with_reference']+=1
                    ids=set().union(*(explicit_ids(s) for s in refs))
                    all_pmids.update(ids)
                    if not ids:
                        counts['references_without_explicit_pmid']+=1;continue
                    if len(ids)>1:
                        counts['records_with_multiple_explicit_pmids']+=1;continue
                    counts['records_with_single_explicit_pmid']+=1
                    single_pmids.update(ids);single_codes[status]+=1
                    if len(report_ids)==1 and report_ids[0]:
                        candidate_cases.add(report_ids[0])
                    else:counts['single_pmid_missing_or_ambiguous_report_id']+=1
    if not counts['report_records']:raise ValueError('No safetyreport records found')
    keys=('report_records','records_with_reference','references_without_explicit_pmid','records_with_multiple_explicit_pmids','records_with_single_explicit_pmid','single_pmid_missing_or_ambiguous_report_id','seriousness_1','seriousness_2','seriousness_unknown')
    assert counts['records_with_reference']==sum(counts[k] for k in ('references_without_explicit_pmid','records_with_multiple_explicit_pmids','records_with_single_explicit_pmid'))
    return {'xml_members':len(members),'counts':{k:counts[k] for k in keys},'unique_explicit_candidate_pmids':len(all_pmids),'unique_single_candidate_pmids':len(single_pmids),'unique_report_ids_among_single_candidates':len(candidate_cases),'single_candidate_record_seriousness':{k:single_codes[k] for k in ('1','2','unknown')},'scope':'Quarterly record/version feasibility only; identifiers and labels not validated at article level; no predictions or independence claim'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--archive',type=Path);p.add_argument('--out',type=Path,default=Path('results/external_pilot.json'));a=p.parse_args()
    path=a.archive or Path('data/faers_xml_2024q2.zip')
    if a.archive is None and not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        temp=path.with_suffix('.partial')
        try:
            with urllib.request.urlopen(URL,timeout=90) as response,temp.open('wb') as f:
                # Official archive is approximately 126 MB. Refuse unexpectedly large response.
                total=0
                while chunk:=response.read(1024*1024):
                    total+=len(chunk)
                    if total>300*1024**2:raise ValueError('Download exceeds pilot bound')
                    f.write(chunk)
            temp.replace(path)
        finally:
            if temp.exists():temp.unlink()
    with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    result=audit_archive(path)
    result.update({'source':URL if a.archive is None else 'caller-supplied local archive','archive_sha256':digest,'archive_bytes':path.stat().st_size})
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=='__main__':
    try:main()
    except Exception as exc:
        # Avoid printing raw XML, identifiers, arbitrary citation text or paths in CI.
        raise SystemExit('External pilot failed: '+type(exc).__name__) from None
