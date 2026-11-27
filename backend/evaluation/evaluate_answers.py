import argparse
import csv
import hashlib
import json
import re
import time
import unicodedata
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from statistics import mean

BASE = Path(__file__).resolve().parent
REPORT = BASE / 'reports' / 'answer_report.json'
CSV = REPORT.with_suffix('.csv')
ABSTENTIONS = {
    'not specified in the retrieved documentation.',
    'the requested information was not found in the uploaded documents.'
}

def normalize(text):
    text = unicodedata.normalize('NFKC', text).casefold()
    text = re.sub(r'\[source\s+\d+\]', '', text)
    text = re.sub(r'[^\w]+', ' ', text)
    return ' '.join(text.split())

def fact_matches(answer, facts):
    # Conservative phrase matching, not semantic correctness.
    normalized = ' ' + normalize(answer) + ' '
    return [{'fact': fact, 'matched': bool(normalize(fact)) and
             (' ' + normalize(fact) + ' ') in normalized} for fact in facts]

def evaluate(case, url, timeout):
    payload = { 'question': case['question'], 'document_ids': case['document_ids'], 'top_k': 5 }
    result = {'case_id': case['id'], 'category': case['category'],
              'question': case['question'], 'should_abstain': case['should_abstain'],
              'expected_facts': case['expected_facts'], 'expected_evidence': case['expected_evidence'],
              'manual_correctness': 'pending', 'manual_notes': ''}
    start = time.perf_counter()
    try:
        req = Request(url, data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'}, method='POST')
        with urlopen(req, timeout=timeout) as response:
            data = json.load(response)
        answer = data['answer']
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError('Empty or invalid answer')
        result['latency_ms'] = round((time.perf_counter()-start)*1000, 2)
        abstained = answer.strip().casefold() in ABSTENTIONS
        matches = fact_matches(answer, case['expected_facts'])
        grounding = data.get('grounding') or {}
        result.update(status='success', answer=answer, abstained=abstained,
                      abstention_correct=abstained == case['should_abstain'],
                      fact_matches=matches,
                      expected_fact_coverage=round(mean(m['matched'] for m in matches),4) if matches else None,
                      grounding_score=grounding.get('grounding_score'),
                      citation_coverage=grounding.get('citation_coverage'),
                      grounding_status=grounding.get('status'),
                      context_tokens=data.get('context_stats',{}).get('estimated_context_tokens'),
                      response=data)
    except Exception as exc:
        result.update(status='error', latency_ms=round((time.perf_counter()-start)*1000,2), error=str(exc))
        if isinstance(exc, HTTPError):
            result['http_status'] = exc.code
            result['error_body'] = exc.read().decode('utf-8', errors='replace')[:4000]
    return result

def summarize(rows, total):
    ok = [r for r in rows if r['status']=='success']
    positive = [r for r in ok if not r['should_abstain']]
    negative = [r for r in ok if r['should_abstain']]
    def avg(key, subset):
        values = [r[key] for r in subset if r.get(key) is not None]
        return round(mean(values),4) if values else None
    return {'total_cases':total, 'attempted_cases':len(rows), 'successful_cases':len(ok),
            'failed_cases':len(rows)-len(ok), 'pending_cases':total-len(rows),
            'answerable_successful_cases':len(positive), 'abstention_successful_cases':len(negative),
            'mean_literal_fact_coverage':avg('expected_fact_coverage',positive),
            'mean_grounding_score':avg('grounding_score',ok),
            'mean_citation_coverage':avg('citation_coverage',ok),
            'abstention_success_rate':avg('abstained',negative),
            'false_abstention_rate':avg('abstained',positive),
            'average_success_latency_ms':avg('latency_ms',ok),
            'manual_accuracy':None}

def save(report, cases):
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    rows = report['case_results']
    report['summary'] = summarize(rows, len(cases))
    temp = REPORT.with_suffix('.tmp')
    temp.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    temp.replace(REPORT)
    fields = ['case_id','category','question','status','answer','should_abstain','abstained',
              'abstention_correct','expected_fact_coverage','grounding_score','citation_coverage',
              'grounding_status','context_tokens','latency_ms','manual_correctness','manual_notes','error']
    with CSV.open('w',encoding='utf-8-sig',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=fields,extrasaction='ignore')
        writer.writeheader(); writer.writerows(rows)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url',default='http://127.0.0.1:8000/api/ask/')
    parser.add_argument('--delay',type=float,default=65)
    parser.add_argument('--timeout',type=float,default=300)
    parser.add_argument('--retry-errors',action='store_true')
    parser.add_argument('--limit',type=int,default=None)
    args = parser.parse_args()
    if args.delay < 0 or args.timeout <= 0 or (args.limit is not None and args.limit < 1):
        parser.error('Invalid delay, timeout or limit')
    raw = (BASE/'dataset.json').read_bytes()
    dataset = json.loads(raw)
    cases = dataset['cases']
    config = {'dataset_sha256':hashlib.sha256(raw).hexdigest(),'url':args.url,'top_k':5}
    if REPORT.exists():
        report = json.loads(REPORT.read_text(encoding='utf-8'))
        if report['configuration'] != config:
            raise SystemExit('Dataset or endpoint changed. Archive existing reports before starting a new run.')
    else:
        report = {'configuration':config,'dataset_name':dataset['dataset_name'],
                  'dataset_version':dataset['version'],'case_results':[]}
    existing = {r['case_id']:r for r in report['case_results']}
    pending = [c for c in cases if c['id'] not in existing or
               (args.retry_errors and existing[c['id']]['status']=='error')]
    if args.limit is not None: pending = pending[:args.limit]
    for i, case in enumerate(pending):
        if i: time.sleep(args.delay)
        print(f"Evaluating {case['id']}: {case['question']}",flush=True)
        row = evaluate(case,args.url,args.timeout)
        existing[case['id']] = row
        report['case_results'] = [existing[c['id']] for c in cases if c['id'] in existing]
        save(report,cases)
        print({k:row.get(k) for k in ('status','expected_fact_coverage','grounding_score','abstained','latency_ms','error')},flush=True)
        if row['status']=='error':
            print('Stopped after API error. Resolve it and resume with --retry-errors.',flush=True)
            break
    save(report,cases)
    print('\nFINAL SUMMARY\n'+json.dumps(report['summary'],indent=2))
    print(f'JSON: {REPORT}\nCSV: {CSV}')

if __name__ == '__main__':
    main()
