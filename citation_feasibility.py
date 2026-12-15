"""Identifier yield and publication-date feasibility; no model scores or raw exports."""
import argparse, hashlib, json, re, time, urllib.parse, urllib.request, zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
from external_pilot import URL, explicit_ids, stream_reports, code

ROOT=Path(__file__).resolve().parent
PILOT=ROOT/'research/experiment-009/pilot.json'
DOI=re.compile(r'(?<![A-Za-z0-9])10\.\d{4,9}/[A-Za-z0-9._;()/:+-]+',re.I)
YEAR=re.compile(r'(?<!\d)(?:18|19|20)\d{2}(?!\d)')
EFETCH='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi'

def doi_candidates(text):
    out=set()
    for match in DOI.findall(text):
        s=match.rstrip('.,;:').lower()
        while s.endswith(')') and s.count(')')>s.count('('):
            s=s[:-1]
        if s.split('/',1)[1]:out.add(s)
    return out

def inventory(path, expected):
    n=Counter();all_dois=set();single_pmids=set();doi_only=set();doi_only_codes=Counter()
    with zipfile.ZipFile(path) as z:
        members=[m for m in z.infolist() if not m.is_dir() and m.filename.lower().endswith('.xml')]
        if not members or sum(m.file_size for m in members)>6*1024**3:raise ValueError('Unexpected XML members')
        for member in members:
            with z.open(member) as f:
                for _,flags,refs in stream_reports(f):
                    n['report_records']+=1
                    refs=[r for r in refs if r]
                    if not refs:continue
                    n['literature_records']+=1
                    p=set().union(*(explicit_ids(r) for r in refs));d=set().union(*(doi_candidates(r) for r in refs))
                    all_dois.update(d)
                    if len(p)==1:
                        single_pmids.update(p);n['single_pmid_records']+=1
                    if len(d)==1:n['single_doi_records']+=1
                    if len(d)>1:n['multiple_doi_records']+=1
                    n['both' if p and d else 'pmid_only' if p else 'doi_only' if d else 'neither']+=1
                    if not p and len(d)==1:
                        n['single_doi_only_records']+=1;doi_only.update(d);doi_only_codes[code(flags)]+=1
    ref=expected['counts']
    if (n['report_records'],n['literature_records'],n['single_pmid_records'],len(single_pmids))!=(ref['report_records'],ref['records_with_reference'],ref['records_with_single_explicit_pmid'],expected['unique_single_candidate_pmids']):raise ValueError('Pilot reconciliation failed')
    keys=('report_records','literature_records','single_pmid_records','single_doi_records','multiple_doi_records','both','pmid_only','doi_only','neither','single_doi_only_records')
    assert n['literature_records']==sum(n[k] for k in ('both','pmid_only','doi_only','neither'))
    return {'counts':{k:n[k] for k in keys},'unique_doi_candidates':len(all_dois),'unique_single_doi_only_candidates':len(doi_only),'single_doi_only_record_seriousness':{k:doi_only_codes[k] for k in ('1','2','unknown')},'pilot_reconciliation':True},single_pmids

def date_status(record):
    # Dates refer to publication rather than indexing or report receipt.
    nodes=list(record.findall('./MedlineCitation/Article/Journal/JournalIssue/PubDate'))
    nodes+=list(record.findall('./MedlineCitation/Article/ArticleDate'))
    nodes += [x for x in record.findall('./PubmedData/History/PubMedPubDate') if x.get('PubStatus') in ('epublish','ppublish','aheadofprint')]
    years=[];invalid=False
    for node in nodes:
        y=node.findtext('Year')
        if y:
            if YEAR.fullmatch(y.strip()):years.append(int(y))
            else:invalid=True
        else:
            md=node.findtext('MedlineDate') or ''
            vals=YEAR.findall(md)
            # A single year or full explicit year range; truncated ranges ambiguous.
            if len(vals)==1 and re.search(r'\b\d{4}\s*[-–]\s*\d{2}\b',md):invalid=True
            elif vals:years.extend(int(x) for x in vals)
            else:invalid=True
    if not years or invalid:return 'missing_or_ambiguous_publication_year'
    if min(years)<2023:return 'pre_2023_publication_year'
    if max(years)>2024:return 'after_2024_publication_year'
    return 'date_compatible_candidate'

def summarize_metadata(requested,documents):
    records={};duplicate=set()
    for doc in documents:
        root=ET.fromstring(doc)
        if root.tag!='PubmedArticleSet' or root.find('.//ERROR') is not None:raise ValueError('Unexpected PubMed response')
        for a in root.findall('./PubmedArticle'):
            pmid=a.findtext('./MedlineCitation/PMID')
            if pmid not in requested:continue
            if pmid in records:duplicate.add(pmid)
            records[pmid]=a
    c=Counter();with_abstract=0
    for pmid in requested:
        if pmid in duplicate:c['duplicate_response']+=1;continue
        a=records.get(pmid)
        if a is None:c['unresolved_or_non_journal_article']+=1;continue
        status=date_status(a);c[status]+=1
        if status=='date_compatible_candidate' and any(''.join(x.itertext()).strip() for x in a.findall('./MedlineCitation/Article/Abstract/AbstractText')):with_abstract+=1
    keys=('date_compatible_candidate','missing_or_ambiguous_publication_year','pre_2023_publication_year','after_2024_publication_year','duplicate_response','unresolved_or_non_journal_article')
    assert sum(c.values())==len(requested)
    return {'status':'completed','requested_unique_pmids':len(requested),'counts':{k:c[k] for k in keys},'date_compatible_with_abstract':with_abstract}

def fetch_metadata(pmids):
    documents=[];ids=sorted(pmids)
    for start in range(0,len(ids),50):
        query=urllib.parse.urlencode({'db':'pubmed','id':','.join(ids[start:start+50]),'retmode':'xml','tool':'safetylens_research'})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(EFETCH+'?'+query,timeout=45) as r:
                    body=r.read(25*1024**2+1)
                    if len(body)>25*1024**2:raise ValueError('Response too large')
                    documents.append(body)
                break
            except (OSError,TimeoutError):
                if attempt==2:raise
                time.sleep(3*(attempt+1))
        time.sleep(.6)
    return summarize_metadata(set(ids),documents)

def archive(path,expected):
    if not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.partial')
        try:
            with urllib.request.urlopen(URL,timeout=90) as r,tmp.open('wb') as f:
                n=0
                while chunk:=r.read(1024*1024):
                    n+=len(chunk)
                    if n>300*1024**2:raise ValueError('Archive too large')
                    f.write(chunk)
            tmp.replace(path)
        finally:
            if tmp.exists():tmp.unlink()
    with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!=expected['archive_sha256'] or path.stat().st_size!=expected['archive_bytes']:raise ValueError('Archive changed')
    return digest

def main():
    p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,default=Path('data/faers_xml_2024q2.zip'));p.add_argument('--out',type=Path,default=Path('results/citation_feasibility.json'));a=p.parse_args()
    expected=json.loads(PILOT.read_text())
    digest=archive(a.archive,expected)
    result,pmids=inventory(a.archive,expected)
    try:metadata=fetch_metadata(pmids)
    except Exception as exc:
        # Do not expose request URL, article IDs, XML or citation content.
        metadata={'status':'unavailable','requested_unique_pmids':len(pmids),'error_type':type(exc).__name__}
    result.update({'archive_sha256':digest,'pubmed_metadata':metadata,'scope':'Syntactic identifier yield and publication-year feasibility only; no adjudicated links, independence, article labels or model scores'})
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True,indent=2))

if __name__=='__main__':
    try:main()
    except Exception as e:raise SystemExit('Citation feasibility failed: '+type(e).__name__) from None
