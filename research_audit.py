"""Independent raw-source integrity audit; no model fitting or individual outputs."""
import argparse, hashlib, json, re, unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from itertools import combinations
from pathlib import Path
from safetylens import records

ROOT=Path(__file__).parent
BASE=ROOT/'research/experiment-001/audit.json'
CUTOFFS=(2017,2019)
def norm(x):
    return ' '.join(unicodedata.normalize('NFKC',str(x or '')).casefold().split())
def doi(x):
    s=norm(x)
    return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',s)
def year(x):
    m=re.match(r'^(\d{4})(?!\d)',str(x or ''))
    return int(m[1]) if m and 1800<=int(m[1])<=2026 else None
def period(y):
    return 'unknown' if y is None else 'train' if y<=CUTOFFS[0] else 'validation' if y<=CUTOFFS[1] else 'test'
def report_year(x):
    s=str(x or '').strip()
    if not s:return None,'missing'
    try:
        if len(s)==8:return datetime.strptime(s,'%Y%m%d').year,'valid'
        if len(s)==6:return datetime.strptime(s,'%Y%m').year,'valid'
        if len(s)==4 and 1800<=int(s)<=2026:return int(s),'valid'
    except ValueError:pass
    return None,'invalid'
def version(x):
    s=str(x or '').strip()
    return int(s) if s.isdigit() and int(s)>0 else None
def serious(x):
    return {'1':1,'2':0}.get(str(x))
def resolve(values):
    return next(iter(values)) if len(values)==1 else None
def label(flags):
    flags=list(flags)
    if 1 in flags:return 1
    if flags and all(x==0 for x in flags):return 0
    return None
def latest(by_version):
    if None in by_version:return None
    return resolve(by_version[max(by_version)])
def label_key(x):
    return 'unknown' if x is None else str(x)
def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()
def hash_file(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def collision(groups,meta):
    out=Counter({'groups':0,'rows':0,'cross_period_groups':0,'cross_period_rows':0,'discordant_known_label_groups':0})
    for ids in groups.values():
        if len(ids)<2:continue
        out['groups']+=1;out['rows']+=len(ids)
        ps={meta[i]['period'] for i in ids}-{'unknown'}
        if len(ps)>1:out['cross_period_groups']+=1;out['cross_period_rows']+=len(ids)
        labels={meta[i]['label'] for i in ids}-{None}
        if len(labels)>1:out['discordant_known_label_groups']+=1
    return dict(out)
def shingles(s):
    tokens=re.findall(r'\w+',norm(s))
    return set(zip(tokens,tokens[1:],tokens[2:])) if len(tokens)>=20 else set()
def simhash(grams):
    sums=[0]*64
    for gram in grams:
        h=int.from_bytes(hashlib.blake2b(' '.join(gram).encode(),digest_size=8).digest(),'big')
        for b in range(64):sums[b]+=1 if (h>>b)&1 else -1
    return sum(1<<b for b,v in enumerate(sums) if v>0)
def near_duplicates(texts,meta,max_bucket=200,on_pair=None):
    # Store fingerprints and text only; construct shingles on demand for candidates.
    buckets=defaultdict(list);out=Counter({'eligible_abstracts':0,'short_abstracts':0,'skipped_large_buckets':0,'candidate_pairs':0,'qualifying_pairs':0,'cross_period_pairs':0,'discordant_cross_period_pairs':0})
    for i,s in enumerate(texts):
        g=shingles(s)
        if not g:out['short_abstracts']+=1;continue
        out['eligible_abstracts']+=1;h=simhash(g)
        for b in range(4):buckets[b,(h>>(16*b))&65535].append(i)
    seen=set()
    for ids in buckets.values():
        if len(ids)>max_bucket:out['skipped_large_buckets']+=1;continue
        for i,j in combinations(ids,2):
            if (i,j) in seen:continue
            seen.add((i,j));out['candidate_pairs']+=1
            a,b=shingles(texts[i]),shingles(texts[j])
            if len(a&b)/len(a|b)<.85:continue
            out['qualifying_pairs']+=1
            if on_pair is not None: on_pair(i,j)
            p,q=meta[i]['period'],meta[j]['period']
            if p!=q and 'unknown' not in (p,q):
                out['cross_period_pairs']+=1
                if {meta[i]['label'],meta[j]['label']}=={0,1}:out['discordant_cross_period_pairs']+=1
    return dict(out)
def audit(rows,near=True):
    count=Counter();field=Counter();dates=defaultdict(Counter);codes=Counter()
    groups={k:defaultdict(set) for k in ('pmid','doi','title','abstract','title_abstract','report_id')}
    meta=[];texts=[];local=[];global_cases=defaultdict(lambda:defaultdict(set))
    for row in rows:
        count['source_rows']+=1
        a=row['article'];rs=row['reports'];i=len(meta)
        y=year(a.get('pubdate'));p=period(y)
        title=norm(a.get('title'));abstract=norm(a.get('abstract'));pmid=norm(a.get('pmid'))
        for k in ('pmid','doi','title','abstract','pubdate','publication_types','journal'):
            if not norm(a.get(k)):field['article_missing_'+k]+=1
        if y is None:field['article_year_unparsed']+=1
        if a.get('delete') is True:field['article_deleted']+=1
        eligible=bool(pmid and abstract and a.get('delete') is not True)
        by_id=defaultdict(lambda:defaultdict(set));missing_ids=0
        for r in rs:
            count['source_report_links']+=1
            rid=norm(r.get('safetyreportid'));v=version(r.get('safetyreportversion'));s=serious(r.get('serious'))
            codes[str(r.get('serious')) if s is not None else 'other_or_missing']+=1
            if v is None:field['report_version_missing_or_invalid']+=1
            if not rid:field['report_id_missing']+=1;missing_ids+=1
            else:
                by_id[rid][v].add(s);global_cases[rid][v].add(s);groups['report_id'][rid].add(i)
            if s is None:field['report_serious_missing_or_invalid']+=1
            for key in ('receivedate','receiptdate','transmissiondate'):
                ry,status=report_year(r.get(key));dates[key][status]+=1
                if ry is not None and y is not None:dates[key]['after_publication_year' if ry>y else 'before_publication_year' if ry<y else 'same_publication_year']+=1
        flags=[latest(vs) for vs in by_id.values()]+[None]*missing_ids
        count['same_version_conflicts']+=sum(len(v)>1 for vs in by_id.values() for v in vs.values())
        count['article_mixed_seriousness']+=int(0 in flags and 1 in flags)
        count['articles_without_reports']+=int(not rs)
        lab=label(flags)
        meta.append({'period':p,'year':y,'label':lab,'eligible':eligible,'links':len(flags)})
        local.append((tuple(by_id),missing_ids));texts.append(abstract)
        for key,value in [('pmid',pmid),('doi',doi(a.get('doi'))),('title',title),('abstract',abstract),('title_abstract',title+' '+abstract if title or abstract else '')]:
            if value:groups[key][sha(value)].add(i)
    labels=Counter();by_year=defaultdict(Counter);multiplicity=defaultdict(Counter);splits=defaultdict(Counter);changes=Counter()
    for i,m in enumerate(meta):
        ids,missing=local[i];new=label([latest(global_cases[r]) for r in ids]+[None]*missing)
        changes[label_key(m['label'])+'->'+label_key(new)]+=1
        if not m['eligible']:continue
        k=label_key(m['label']);labels[k]+=1;by_year[str(m['year'])][k]+=1;splits[m['period']][k]+=1
        n=m['links'];band='0' if n==0 else '1' if n==1 else '2-5' if n<=5 else '6-20' if n<=20 else '21+'
        multiplicity[band][k]+=1
    return {'counts':dict(count),'missing_and_invalid':dict(field),'seriousness_codes':dict(codes),'report_date_relations':dict(dates),'eligible_article_labels':dict(labels),'eligible_by_year':dict(by_year),'eligible_by_report_count':dict(multiplicity),'eligible_by_period':dict(splits),'global_latest_label_transitions':dict(changes),'collisions':{k:collision(g,meta) for k,g in groups.items()},'near_duplicates':near_duplicates(texts,meta) if near else None}
def main():
    p=argparse.ArgumentParser();p.add_argument('--data-dir',type=Path,default=Path('data'));p.add_argument('--out',type=Path,default=Path('results/integrity_audit.json'));p.add_argument('--skip-near',action='store_true');args=p.parse_args()
    from huggingface_hub import hf_hub_download
    base=json.loads(BASE.read_text())
    files=[]
    for name,expected in base['sha256'].items():
        path=Path(hf_hub_download('BioDEX/raw_dataset',name,repo_type='dataset',revision=base['revision'],local_dir=args.data_dir))
        if hash_file(path)!=expected:raise ValueError('Hash mismatch: '+name)
        files.append(path)
    result=audit((row for f in files for row in records(f)),near=not args.skip_near)
    result['revision']=base['revision'];result['verified_source_hashes']=len(files)
    result['reconciliation']={'source_rows_match':result['counts'].get('source_rows')==base['source_rows'],'source_report_links_match':result['counts'].get('source_report_links')==base['source_report_links'],'strict_raw_eligible_labels_match':result['eligible_article_labels']==base['label_counts_before_split'],'raw_period_counts_match':{k:sum(v.values()) for k,v in result['eligible_by_period'].items()}=={k:v['n'] for k,v in base['splits'].items()}}
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
