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

NAME='Tool Call Gate'
NOTICE='Checks observed calls against explicit policies. Passing does not validate the truth of the answer or prove an external action succeeded.'
def matches(actual,expected):
    if isinstance(expected,dict): return isinstance(actual,dict) and all(k in actual and matches(actual[k],v) for k,v in expected.items())
    if isinstance(expected,list): return isinstance(actual,list) and len(actual)==len(expected) and all(matches(x,y) for x,y in zip(actual,expected))
    return type(actual)==type(expected) and actual==expected
def calls_of(r):
    if 'calls' in r:
        require('messages' not in r,'Choose calls or messages')
        seq=r['calls']
    else:
        seq=[]
        require(type(r['messages']) is list,'Expected messages list')
        for msg in r['messages']:
            require('role' in obj(msg),'Missing role')
            if msg['role']=='assistant':
                for t in msg.get('tool_calls',[]):
                    f=t['function']
                    seq.append(dict(name=f['name'],args=decode(f['arguments']) if isinstance(f['arguments'],str) else f['arguments']))
    require(isinstance(seq,list),'Expected calls array')
    for c in seq:
        schema(c,['name','args'],['ok'])
        label(c['name']);obj(c['args']);require(type(c.get('ok',True)) is bool,'ok must be boolean')
    return seq
def analyze(cfg,path):
    schema(cfg,['cases'])
    allcases=obj(cfg['cases']);require(allcases,'No policies')
    runs={}
    for row in lines(path):
        schema(row,['id'],['calls','messages'])
        key=label(row['id'])
        require(key not in runs,'Duplicate run id')
        runs[key]=calls_of(row)
    out=[]
    for k,p in allcases.items():
        label(k);schema(p,['steps','allowed','max_calls'],['max_each','require_success'])
        allowed=strings(p['allowed']);steps=p['steps'];cap=integer(p['max_calls'])
        require(type(steps) is list and len(steps)<=cap,'Invalid steps or cap')
        require(type(p.get('require_success',False)) is bool,'require_success must be boolean')
        limits=obj(p.get('max_each',{}))
        for name,limit in limits.items():
            require(name in allowed,'Unknown tool in max_each');integer(limit)
        for step in steps:
            schema(step,['name'],['args']);require(step['name'] in allowed,'Required tool not allowed');obj(step.get('args',{}))
        if k not in runs:out.append(result(k,['Expected run missing'],'No evidence'));continue
        calls=runs[k];issues=[];counts=Counter(c['name'] for c in calls)
        if len(calls)>cap:issues.append('Total tool budget exceeded')
        for name,count in counts.items():
            if name not in allowed:issues.append('Unexpected tool: '+name)
            if name in limits and count>limits[name]:issues.append('Repeat limit: '+name)
        pos=0
        for i,c in enumerate(calls):
            if c.get('ok') is False or (p.get('require_success') and 'ok' not in c):
                issues.append('Unsuccessful or unconfirmed call #'+str(i+1));continue
            if pos<len(steps) and c['name']==steps[pos]['name'] and matches(c['args'],steps[pos].get('args',{})):pos+=1
        if pos<len(steps):
            s=steps[pos];same=[c for c in calls if c['name']==s['name']]
            why='missing' if not same else 'arguments differ' if not any(matches(c['args'],s.get('args',{})) for c in same) else 'order or success mismatch'
            issues.append('Step '+str(pos+1)+' '+s['name']+': '+why)
        out.append(result(k,issues,f'{len(calls)} calls · {pos}/{len(steps)} ordered steps'))
    for k in runs.keys()-allcases.keys():out.append(result(k,['Run has no policy'],'Unexpected ID'))
    return out,f'{len(runs)} runs · {sum(map(len,runs.values()))} calls'

if __name__=="__main__": sys.exit(main())
