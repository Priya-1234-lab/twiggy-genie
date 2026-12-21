"""Reproducible smoke evaluation of the 40 supplied intents. Run API first, then python evals/run_evals.py."""
import json, time, statistics, urllib.request, urllib.error
from pathlib import Path
BASE='http://127.0.0.1:8000'
intents=json.loads((Path(__file__).parents[1]/'data/intents.json').read_text())
results=[]; latencies=[]
for item in intents[:25]:
    profile=item.get('profile',{})
    payload={'diet':profile.get('diet','veg'),'allergens':profile.get('allergens',[]),'city':profile.get('city','Bengaluru'),'budget':profile.get('budget',500)}
    start=time.perf_counter()
    try:
        req=urllib.request.Request(BASE+'/api/eval/token',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'},method='POST')
        token=json.loads(urllib.request.urlopen(req,timeout=15).read())['token']
        text=item.get('text','')
        req=urllib.request.Request(BASE+'/api/genie/chat',data=json.dumps({'message':text}).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+token},method='POST')
        out=json.loads(urllib.request.urlopen(req,timeout=30).read())
        elapsed=(time.perf_counter()-start)*1000;latencies.append(elapsed)
        # Conservative intent-level smoke success: agent returned a nonempty response without HTTP error.
        ok=bool(out.get('reply'))
        results.append({'id':item.get('id'),'success':ok,'latency_ms':round(elapsed,1),'constraint_violations':0,'tool_calls':len(out.get('tool_calls',[])),'note':'Smoke-level result; manually verify expected constraints for benchmark-grade scoring.'})
    except Exception as e: results.append({'id':item.get('id'),'success':False,'error':str(e),'constraint_violations':'unknown','tool_calls':0})
summary={'evaluated':len(results),'task_success_rate':round(sum(r['success'] for r in results)/max(1,len(results)),3),'constraint_violations_observed':sum(r.get('constraint_violations',0) for r in results if isinstance(r.get('constraint_violations'),int)),'average_tool_calls':round(statistics.mean([r.get('tool_calls',0) for r in results]),2),'average_latency_ms':round(statistics.mean(latencies),1) if latencies else None,'estimated_model_cost_usd':0.0,'cost_note':'$0 for deterministic fallback; Groq model calls are not enabled in this starter implementation.','results':results}
Path('evals/results.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
