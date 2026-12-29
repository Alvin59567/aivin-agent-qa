"""AIVIN Developer Tools 1.0 | Python 3.10+ | Standard library only."""
import argparse, datetime, html, json, math, pathlib, re, sys
import xml.etree.ElementTree as ET
from decimal import Decimal as D
from pathlib import Path
from collections import Counter, defaultdict

def require(condition,msg):
    if not condition: raise ValueError(msg)
def obj(x):
    require(isinstance(x,dict),'Expected a JSON object')
    return x
def label(x):
    require(type(x) is str and x.strip() and len(x)<=240,'Expected a nonempty label (max 240 characters)')
    return x
def strings(x):
    require(type(x) is list,'Expected a list of strings')
    return [label(y) for y in x]
def number(x):
    require(type(x) in (int,float) and 0<=x<=10**14 and math.isfinite(x),'Expected a nonnegative finite number')
    return D(str(x))
def integer(x):
    require(type(x) is int,'Expected an integer')
    number(x)
    return x
def limited(path):
    p=Path(path)
    require(p.stat().st_size<=25_000_000,'File exceeds 25 MB')
    return p.read_text(encoding='utf-8-sig')
def unique(pairs):
    r={}
    for k,v in pairs:
        require(k not in r,'Duplicate JSON field')
        r[k]=v
    return r
def decode(s):
    return obj(json.loads(s,object_pairs_hook=unique,parse_constant=lambda _:require(False,'Nonfinite number'),parse_float=lambda v:float(number(float(v))) if float(v)>=0 else -float(number(-float(v)))))
def lines(path):
    rows=[decode(row) for row in limited(path).splitlines() if row.strip()]
    require(rows,'Empty input')
    return rows
def schema(d,needed,other=()):
    require(set(needed)<=set(obj(d)) and set(d)<=set(needed)|set(other),'Check required and unknown fields. Expected '+', '.join(list(needed)+list(other)))
def result(key,issues,detail):
    return dict(id=key,status='FAIL' if issues else 'PASS',issues=issues,detail=detail)
def output(report,folder):
    folder.mkdir(parents=True,exist_ok=False)
    rows=report['checks']
    esc=lambda v:html.escape(str(v))
    n=sum(r['status']=='FAIL' for r in rows)
    main=report['status']
    table=''.join('<tr><td><strong>'+esc(r['id'])+'</strong></td><td class="'+r['status']+'">'+r['status']+'</td><td>'+esc(r['detail'])+'</td><td>'+('<br>'.join(map(esc,r['issues'])) or '—')+'</td></tr>' for r in sorted(rows,key=lambda r:r['status']))
    style="""*{box-sizing:border-box}body{background:#eef2f5;color:#122138;font:16px/1.5 Arial;margin:0}main{max-width:1180px;margin:auto;padding:44px 32px}header{display:flex;align-items:center;justify-content:space-between;font-weight:bold;font-size:13px;letter-spacing:1px}h1{font: normal 46px Georgia;margin:26px 0 10px}.bar{background:#10273c;color:white;padding:20px;border-radius:14px;margin:20px 0 24px;display:flex;gap:24px;flex-wrap:wrap}.bar b{color:#baf4f3}table{width:100%;background:white;text-align:left;border-collapse:collapse;border-radius:14px;overflow:hidden}th,td{padding:17px;border-bottom:1px solid #dedfea;overflow-wrap:anywhere}th{color:#435267;font-size:13px}.FAIL{color:#b43122;font-weight:bold}.PASS{color:#096650;font-weight:bold}small{display:block;margin-top:22px;color:#456;line-height:1.5}tr{break-inside:avoid} @media(max-width:640px){main{padding:18px 10px}th,td{padding:6px;font-size:12px}h1{font-size:32px}}"""
    page=f'<!doctype html><html lang="en"><meta charset=utf-8><meta name="viewport" content="width=device-width,initial-scale=1"><title>{NAME}</title><style>{style}</style><main><header>AIVIN / DEVELOPER TOOLS <span>{esc(report["utc"][:10])} UTC</span></header><h1>{NAME}</h1><div class=bar><b>{main}</b><span>{n} failed</span><span>{len(rows)-n} passed</span><span>{esc(report["summary"])}</span></div><table><thead><tr><th>Check</th><th>Result</th><th>Evidence</th><th>Findings</th></tr></thead><tbody>{table}</tbody></table><small>{NOTICE}</small></main></html>'
    (folder/'report.html').write_text(page,encoding='utf8')
    (folder/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    suite=ET.Element('testsuite',name=NAME,tests=str(len(rows)),failures=str(n),errors='0',skipped='0')
    clean=lambda s:re.sub('[^\u0009\u000A\u000D\u0020-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]','?',s)
    for r in rows:
        c=ET.SubElement(suite,'testcase',name=clean(r['id']),classname=NAME)
        if r['issues']: ET.SubElement(c,'failure',message=clean(' | '.join(r['issues'])))
        ET.SubElement(c,'system-out').text=clean(r['detail'])
    ET.ElementTree(suite).write(folder/'junit.xml',encoding='utf-8',xml_declaration=True)
def main():
    p=argparse.ArgumentParser(description=NAME)
    p.add_argument('policy',type=Path)
    p.add_argument('evidence',type=Path)
    p.add_argument('--out',type=Path,required=True,help='New output directory. Existing paths are never replaced.')
    a=p.parse_args()
    try:
        checks,summary=analyze(decode(limited(a.policy)),a.evidence)
        require(checks,'No checks were run')
        status='FAIL' if any(r['issues'] for r in checks) else 'PASS'
        output(dict(tool=NAME,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status=status,summary=summary,checks=checks),a.out)
        print(status,summary,'| reports:',a.out)
        return int(status=='FAIL')
    except (ValueError,KeyError,TypeError,ArithmeticError,OSError,ET.ParseError,RecursionError) as e:
        print('INPUT OR OUTPUT ERROR:',str(e)[:240],file=sys.stderr)
        return 2

NAME='Acceptance Evidence'
NOTICE='Mapped test outcomes only. Verify that the XML comes from this revision and that each test actually covers the requirement. A green report cannot prove coverage on its own.'
def analyze(cfg,path):
    schema(cfg,['requirements'],['min_tests','allow_unmapped_skips'])
    req=obj(cfg['requirements']);require(req,'No requirements')
    require(type(cfg.get('allow_unmapped_skips',False)) is bool,'Invalid skip option')
    text=limited(path)
    require(not re.search('<!DOCTYPE|<!ENTITY',text,re.I),'Use plain JUnit XML without DTDs')
    tree=ET.fromstring(text)
    for e in tree.iter():e.tag=e.tag.split('}')[-1]
    require(tree.tag in ('testsuite','testsuites'),'Use testsuite or testsuites root')
    seen=defaultdict(list)
    for e in tree.iter('testcase'):
        ref=(e.get('classname','')+'::'+label(e.get('name')))
        tags={x.tag for x in e}
        if 'error' in tags:status='error'
        elif 'failure' in tags:status='failed'
        elif 'skipped' in tags or e.get('status','').lower() in ('skipped','notrun','disabled'):status='skipped'
        elif e.get('status','').lower() not in ('','run','passed','pass','success','completed') or tags-{'system-out','system-err','properties'}:status='unknown'
        else:status='passed'
        seen[ref].append(status)
    used=set();out=[]
    for k,refs in req.items():
        label(k);refs=strings(refs);require(refs and len(set(refs))==len(refs),'Expected unique test IDs per requirement')
        issues=[]
        for ref in refs:
            used.add(ref);hits=seen.get(ref,[])
            if len(hits)!=1:issues.append(('Duplicate' if hits else 'Missing')+': '+ref)
            elif hits[0]!='passed':issues.append(hits[0].capitalize()+': '+ref)
        out.append(result(k,issues,f'{len(refs)-len(issues)}/{len(refs)} passing · '+', '.join(refs)))
    total=sum(map(len,seen.values()));issues=[]
    if total<max(1,integer(cfg.get('min_tests',1))):issues.append('Below minimum test count')
    for ref,hits in seen.items():
        if ref not in used and (len(hits)!=1 or hits[0]!='passed' and not(hits[0]=='skipped' and cfg.get('allow_unmapped_skips'))):issues.append('Unmapped non-pass or duplicate: '+ref)
    for suite in tree.iter():
        if suite.tag not in ('testsuites','testsuite'):continue
        if any(c.tag in ('error','failure') for c in suite):issues.append('Suite-level error')
        for attr in ['errors','failures']:
            if int(suite.get(attr,'0')):issues.append('Suite reports '+attr)
        if 'tests' in suite.attrib and int(suite.get('tests'))!=sum(1 for e in suite.iter('testcase')):issues.append('Suite count mismatch')
        if not cfg.get('allow_unmapped_skips') and int(suite.get('skipped','0')):issues.append('Suite reports skipped tests')
    out.append(result('Suite integrity',sorted(set(issues)),f'{total} test records · {len(set(seen)-used)} unmapped IDs'))
    return out,f'{len(req)} requirements · {total} tests'

if __name__=="__main__": sys.exit(main())
