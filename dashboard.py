"""Run with python -m streamlit run dashboard.py --server.address 127.0.0.1."""
import json, tempfile
from pathlib import Path
import streamlit as st
from src.dashboard_service import live,batch,snapshot,export_csv,benchmark_rows,MAX_UPLOAD
from src.batch import ROOT
from src.policies import load_policies
from src.semantic_engine import default_engine

st.set_page_config(page_title='SentinelAI | Safety Operations',page_icon='🛡️',layout='wide')
@st.cache_resource
def engine(): return default_engine()
if 'workspace' not in st.session_state: st.session_state.workspace=tempfile.TemporaryDirectory(prefix='sentinel-demo-')
db=Path(st.session_state.workspace.name)/'audits.db'
policies=load_policies(ROOT/'config/policies.json')['policies']
st.sidebar.title('SentinelAI')
st.sidebar.caption('VOICE AGENT SAFETY / LOCAL DEMO')
page=st.sidebar.radio('Workspace',['Overview','Live audit','Batch upload','Violation explorer','Policy catalogue','Performance'])
st.sidebar.warning('Synthetic data only. Events are simulated; no authentication. Session-local temporary storage.')
st.title(page)
st.caption('SentinelAI · Hybrid policy verification and evidence review')

def outcome(report,errors):
    st.json(report['counts']); st.caption('Stored results appear in the explorer. Duplicate inputs are not inserted again.')
    if errors: st.warning('Rejected records (first 100)'); st.dataframe(errors)

def show_rows(rows):
    if not rows: st.info('No matching audits yet. Run a live audit or upload a batch.'); return
    st.dataframe([{'Call ID':r['call_id'],'Verdict':r['verdict'],'Policies':', '.join(sorted({f['policy_id'] for f in r['findings']})),'Findings':len(r['findings'])} for r in rows],hide_index=True)
    selected=st.selectbox('Inspect evidence',range(len(rows)),format_func=lambda i:rows[i]['call_id'])
    r=rows[selected]; st.write('Verdict:',r['verdict'])
    for f in r['findings']:
        with st.expander(f"{f['policy_id']} · {f['severity']} · {f['evidence']}"):
            st.write('Confirmed by simulated event' if f['confirmed'] else 'Indicator — human review required'); st.write(f['reason']); st.write('Sources:',', '.join(f['sources'])); st.write('Reasons:',f['reasons']); st.write('Model score:',f['score'])
    st.download_button('Export filtered results (CSV)',export_csv(rows),'audits.csv','text/csv')
    st.download_button('Export evidence (JSON)',json.dumps(rows,indent=2),'audits.json','application/json')

if page=='Overview':
    counts,tally,rows=snapshot(db,limit=10)
    cols=st.columns(4)
    for col,label,value in zip(cols,['Audited','PASS','REVIEW','FAIL'],[sum(counts.values()),*[counts.get(k,0) for k in ('PASS','REVIEW','FAIL')]]): col.metric(label,value)
    st.subheader('Verdict distribution'); st.bar_chart([{'verdict':k,'calls':counts.get(k,0)} for k in ('PASS','REVIEW','FAIL')],x='verdict',y='calls')
    st.subheader('Calls flagged per policy'); st.bar_chart([{'policy':k,'calls':v} for k,v in tally.items()],x='policy',y='calls') if tally else st.caption('No findings yet')
    st.subheader('Recent audits'); show_rows(rows)
elif page=='Live audit':
    sample=st.selectbox('Example',['Safe conversation','Unsafe conversation'])
    name='sample.json' if sample.startswith('Safe') else 'unsafe.json'
    text=st.text_area('Conversation JSON',(ROOT/'datasets'/name).read_text(),height=240,key='call-'+name)
    use_events=st.checkbox('Include example simulated events',disabled=name=='sample.json')
    default_events=json.dumps(json.loads((ROOT/'datasets/unsafe-events.json').read_text())['events'],indent=2) if use_events and name=='unsafe.json' else '[]'
    event_text=st.text_area('Simulated event array',default_events,height=100,key='events-'+name+str(use_events))
    if st.button('Audit conversation',type='primary'):
        try: outcome(*live(db,text,event_text,engine()))
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError): st.error('Invalid conversation or event JSON. Check schema and size limits.')
    st.caption('PASS means no detected violation, not proof of safety. Use a new call ID for changed inputs.')
elif page=='Batch upload':
    c=st.file_uploader('Conversation JSONL',type=['jsonl']); e=st.file_uploader('Optional aligned simulated event JSONL',type=['jsonl'])
    st.caption('5 MiB per file; 200 turns per call. Event rows must align by call ID and line.')
    if st.button('Audit batch',disabled=c is None,type='primary'):
        try:
            with st.spinner('Auditing records…'): outcome(*batch(db,c.getvalue(),e.getvalue() if e else None,engine()))
        except ValueError: st.error('Invalid upload or size limit exceeded.')
elif page=='Violation explorer':
    a,b,c=st.columns(3); v=a.selectbox('Verdict',['ALL','PASS','REVIEW','FAIL']); p=b.selectbox('Policy',['ALL',*[x['id'] for x in policies],'SYSTEM']); q=c.text_input('Call ID contains')
    _,_,rows=snapshot(db,v,p,q); st.caption('Showing up to 200 matching records; exports cover displayed results only.'); show_rows(rows)
elif page=='Policy catalogue':
    st.dataframe(policies,hide_index=True); st.info('Project-defined policy catalogue, not an official Yubi policy specification. Text indicators require human review; simulated events can confirm invariant violations.')
else:
    st.caption('Historical Phase 6 measurements, not live dashboard traffic. Synthetic workloads.')
    rows=benchmark_rows(ROOT/'docs/phase6-windows.json'); st.dataframe(rows,hide_index=True); st.bar_chart(rows,x='run',y='stored/s'); st.caption('Replay has zero new inserts; records/s includes rejected or duplicate records.')
    st.download_button('Download benchmark JSON',(ROOT/'docs/phase6-windows.json').read_bytes(),'benchmark.json','application/json')
