import streamlit as st
import pandas as pd
from integration import run,Store,approved_parameters,encode
from communication import STATUSES,CHANNELS,recipients
st.set_page_config(page_title='CivicSync',layout='wide')
st.title('CivicSync | Integrated outage operations')
st.caption('Synthetic demonstration only. No messages sent. Crew arrival is not restoration.')
store=Store()
scenario=st.sidebar.selectbox('Scenario',['mixed','nearby','widespread','delayed','missing'])
seed=st.sidebar.number_input('Seed',0,9999,42)
radius=st.sidebar.slider('Radius (m)',100,1500,500,50)
window=st.sidebar.slider('Window (min)',5,90,30,5)
params=st.session_state.get('approved')
if st.sidebar.button('Reset calibration'): st.session_state.pop('approved',None); st.rerun()
if st.sidebar.button('Run workflow') or 'run' not in st.session_state:
    st.session_state['run']=run(seed,scenario,radius,window,params); store.persist(st.session_state['run'])
r=st.session_state['run']; st.caption('Active run: '+r['run_id']+' | '+str(r['config']))
for col,(label,val) in zip(st.columns(4),[('Households',len(r['homes'])),('Incidents',len(r['predictions'])),('Quality gate','Pass' if r['passed'] else 'Fail'),('Outcome coverage',f"{r['metrics']['coverage']:.0%}")]): col.metric(label,val)
if not r['passed']: st.warning('Correlation gate failed; numerical and personalized notifications withheld.')
a,b,c,d=st.tabs(['Operations','Communicate','Learn','Audit history'])
with a:
    st.dataframe(pd.DataFrame(r['predictions']))
    points=pd.DataFrame(r['homes'])[['lat','lon']].assign(color='#999999',size=12)
    for rows,color,size in [(r['groups'],'#ea580c',40),(r['predictions'],'#dc2626',100),(r['crews'],'#2563eb',100)]:
        if rows: points=pd.concat([points,pd.DataFrame(rows)[['lat','lon']].dropna().assign(color=color,size=size)])
    st.map(points,color='color',size='size'); st.json(r['quality']); st.json(r['metrics']); st.dataframe(pd.DataFrame(r['outcomes']))
with b:
    if r['predictions']:
        incident=st.selectbox('Incident',[x['incident'] for x in r['predictions']]); status=st.selectbox('Operator-confirmed simulated status',STATUSES); channel=st.selectbox('Channel',CHANNELS)
        household=st.selectbox('Recipient',[None]+(recipients(r['groups'],incident) if r['passed'] else [])); confirmed=st.checkbox('Explicit simulated restoration confirmation')
        if st.button('Generate and save simulated notification'):
            try: st.write(store.notify(r,incident,status,channel,household,confirmed)['body'])
            except ValueError as e: st.error(str(e))
with c:
    if st.button('Run independent learning benchmark'): st.session_state['learning']=store.learn()
    if 'learning' in st.session_state:
        result=st.session_state['learning']; st.json({k:v for k,v in result.items() if k not in ('grouping_runs','scenarios')})
        if st.button('Approve improved ETA calibration for next run'):
            try: st.session_state['approved']=approved_parameters(result); st.success('Approved for next workflow run only.')
            except ValueError as e: st.error(str(e))
with d:
    for kind in ('run','notification','calibration'):
        records=store.records(kind); st.write(kind, len(records)); st.download_button('Export '+kind,encode(records),kind+'.json','application/json')
        if kind=='notification': st.dataframe(pd.DataFrame(records))

from experience import cases,train,timeline,benchmark,feedback
st.divider()
st.header('Customer experience | CivicSync 2.0')
st.caption('Independent synthetic customer journey demonstration; not a live utility feed or a prediction for the active operations incident.')
case_list=list(cases(int(seed)))
case=case_list[st.selectbox('Customer journey scenario',range(len(case_list)),format_func=lambda i: f"Case {i+1} | {case_list[i]['kind']}")]
minute=st.slider('Simulated elapsed minutes',0,300,0)
mode=st.radio('Communication strategy',['Proactive','Reactive'],horizontal=True)
events=timeline(case,train(),mode=='Proactive')
visible=[e for e in events if e['minute']<=minute]
if visible:
    st.info(visible[-1]['message']); st.dataframe(pd.DataFrame(visible))
else: st.write('Awaiting outage acknowledgment.')
if st.button('Save visible simulated notifications'):
    from integration import key
    for event in visible:
        record=dict(case=case['id'],mode=mode,**event); store.save('experience_event',key(record),record)
if any(e['status']=='Restored' for e in visible):
    restored=st.radio('Is your service restored?',['Yes','No'])
    rating=st.slider('Communication satisfaction',1,5,3)
    comment=st.text_area('Feedback (synthetic only)')
    if st.button('Submit simulated feedback'):
        record=feedback(store,case,restored=='Yes',rating,comment)
        st.success('Feedback saved. '+('Follow-up required.' if record['follow_up'] else 'Service confirmed.'))
if st.button('Compare communication strategies'):
    st.session_state['cx_benchmark']=benchmark()
if 'cx_benchmark' in st.session_state:
    st.dataframe(pd.DataFrame(st.session_state['cx_benchmark']).T)
    st.caption('Call counts are modeled assumptions, not observed behavior. Restoration duration is identical across strategies.')
records=store.records('customer_feedback')
if records:
    st.metric('Submitted feedback mean rating',round(sum(x['rating'] for x in records)/len(records),2))
    st.dataframe(pd.DataFrame(records))
    st.download_button('Export customer feedback',encode(records),'customer_feedback.json')

import services as ms
st.divider()
st.header('CivicSync 3.0 | Multi-service experience')
st.caption('Independent synthetic service scenarios; no live agency data or dispatch. For immediate hazards contact the appropriate emergency or utility service. Water repair confirmation does not establish drinking-water safety.')
service=st.selectbox('Service category',list(ms.SERVICES))
service_cases=list(ms.cases(service,int(seed)))
sc=service_cases[st.selectbox('Service incident',range(len(service_cases)),format_func=lambda i: f"{service_cases[i]['kind']} | {service_cases[i]['asset']} | {i+1}")]
st.write('Priority:',ms.priority(sc))
st.map(pd.DataFrame([sc])[['lat','lon']])
strategy=st.radio('Service communication strategy',['Proactive','Reactive'],key='ms_strategy')
clock=st.slider('Service simulation elapsed minutes',0,6000,0,key='ms_clock')
updates=[e for e in ms.timeline(sc,ms.train(service),strategy=='Proactive') if e['minute']<=clock]
if updates:
    st.info(updates[-1]['message']); st.dataframe(pd.DataFrame(updates))
else: st.write('Awaiting acknowledgment.')
if any(e['status']=='Verified' for e in updates):
    resolved=st.radio('Is your reported issue resolved?',['Yes','No'],key='ms_resolved')
    score=st.slider('Service communication rating',1,5,3,key='ms_rating')
    note=st.text_area('Service feedback (synthetic only)',key='ms_note')
    if st.button('Save service feedback'):
        result=ms.feedback(store,sc,resolved=='Yes',score,note); st.success('Follow-up required' if result['follow_up'] else 'Feedback recorded')
if st.button('Benchmark all service categories'):
    st.session_state['ms_benchmark']=ms.benchmark()
if 'ms_benchmark' in st.session_state: st.dataframe(pd.DataFrame(st.session_state['ms_benchmark']))
records=store.records('multi_service_feedback')
if records: st.dataframe(pd.DataFrame(records)); st.download_button('Export multi-service feedback',encode(records),'multi_service_feedback.json')

import mobile_api as mob
st.divider()
st.header('Citizen reports | Operations (shared with the mobile app)')
st.caption('Reads the same database as the citizen app (table incidents). Operator updates are simulated; no provider is contacted. Run the mobile API separately: python -m uvicorn mobile_api:app --port 8000')
with mob.connect() as conn: citizen=mob.all_reports(conn)
if not citizen: st.write('No citizen reports yet. Submit one from the mobile app.')
else:
    emergencies=[x for x in citizen if x.get('safety',{}).get('emergency') and x['status']!='Verified']
    if emergencies: st.error(f"{len(emergencies)} open report(s) contain emergency wording (downed lines, gas, fire, injury, flooding or collapse). Review them first.")
    table=pd.DataFrame([dict(emergency='YES' if x.get('safety',{}).get('emergency') else '',id=x['id'][:8],created=x['created'][:19],service=x['service'],kind=x['kind'],status=x['status'],location=x['location'],possible_duplicates=len(x['candidate_ids']),description=x['description']) for x in citizen]).sort_values(['emergency','created'],ascending=[False,False])
    f1,f2=st.columns(2)
    svc=f1.multiselect('Service',sorted(table['service'].unique())); stat=f2.multiselect('Status',mob.STAGES+['Follow-up'])
    if svc: table=table[table['service'].isin(svc)]
    if stat: table=table[table['status'].isin(stat)]
    st.dataframe(table,use_container_width=True)
    if 'lat' in citizen[0]:
        pts=pd.DataFrame([x for x in citizen if x.get('lat') is not None and x.get('lon') is not None])
        if not pts.empty: st.map(pts[['lat','lon']])
    pick=st.selectbox('Report to update',[x['id'] for x in citizen],format_func=lambda i: next(x for x in citizen if x['id']==i)['description'][:60]+' | '+i[:8])
    sel=next(x for x in citizen if x['id']==pick)
    st.write(f"{sel['service']} | {sel['kind'] or 'Needs review'} | {sel['status']} | {sel['department']}")
    if sel.get('safety',{}).get('emergency'):
        st.error('Emergency wording: '+'; '.join(h['label'] for h in sel['safety']['hazards'])+'. The citizen was told to call 911. This demo does not contact anyone.')
    if sel.get('duplicates'):
        st.write('Possible duplicates (suggested, not merged):')
        st.dataframe(pd.DataFrame([dict(id=d['id'][:8],score=d['score'],why=', '.join(d['reasons']),description=next((x['description'] for x in citizen if x['id']==d['id']),''),location=next((x['location'] for x in citizen if x['id']==d['id']),'')) for d in sel['duplicates']]),use_container_width=True)
    elif sel['candidate_ids']: st.write('Possible duplicates (not merged):',[i[:8] for i in sel['candidate_ids']])
    ai=sel.get('ai')
    if ai:
        st.write(f"AI suggestion: {ai['kind']} ({ai['service']}), confidence {ai['confidence']:.0%}"+(' | sent to human review' if ai['review'] else ' | routed automatically')+(' | conflicts with citizen-selected service' if ai.get('conflict') else ''))
        st.caption('Words that supported it: '+(', '.join(ai['evidence']) or 'none')+' | Alternatives: '+', '.join(f"{a['kind']} {a['confidence']:.0%}" for a in ai['alternatives']))
    kinds=list(ms.SERVICES.get(sel['service'],{})) or [k for v in ms.SERVICES.values() for k in v]
    new_kind=st.selectbox('Incident type (set when classification needs review)',[None]+kinds,index=([None]+kinds).index(sel['kind']) if sel['kind'] in kinds else 0)
    new_status=st.selectbox('New status',mob.STAGES)
    confirm=st.checkbox('Explicit simulated repair verification (required for Verified)')
    if st.button('Apply operator update'):
        try:
            with mob.connect() as conn: mob.apply_update(conn,pick,new_status,new_kind if new_kind!=sel['kind'] else None,confirm,'Operations dashboard update')
            st.success('Updated. The citizen app shows the change on its next refresh.'); st.rerun()
        except ValueError as e: st.error(str(e))
    unresolved=[x for x in citizen if x['status']=='Follow-up' or (x['feedback'] and not x['feedback']['resolved'])]
    if unresolved: st.warning(f'{len(unresolved)} report(s) need follow-up: the citizen said the issue is unresolved.')
    rated=[x['feedback']['rating'] for x in citizen if x['feedback']]
    if rated: st.metric('Mean citizen rating (demo data)',round(sum(rated)/len(rated),2))

# ---------------- Learn: feedback themes from citizen reports ----------------
import json as _json
from pathlib import Path as _Path
from feedback_themes import themes as _themes, action as _action
st.divider()
st.header('LEARN | Citizen feedback themes')
st.caption('Rule-based grouping of citizen answers and comments into improvement themes. Shown for review; nothing changes automatically.')
with mob.connect() as conn: _all = mob.all_reports(conn)
_fb = [x for x in _all if x.get('feedback')]
if not _fb: st.write('No citizen feedback yet.')
else:
    _rows = []
    for x in _fb:
        f = x['feedback']
        for t in f.get('themes') or _themes(f.get('comment', ''), f.get('resolved'), f.get('rating')) or ['no theme']:
            _rows.append(dict(theme=t, service=x['service'], rating=f['rating'], comment=f.get('comment', '')))
    _df = pd.DataFrame(_rows)
    _sum = _df.groupby('theme').agg(reports=('theme', 'size'), mean_rating=('rating', 'mean')).reset_index().sort_values('reports', ascending=False)
    _sum['suggested_action'] = _sum['theme'].map(_action); _sum['mean_rating'] = _sum['mean_rating'].round(2)
    st.dataframe(_sum, use_container_width=True); st.dataframe(_df, use_container_width=True)

# ---------------- AI performance: results from the evaluation scripts ----------------
st.divider()
st.header('AI performance | Detect · Analyze · Predict · Inform · Verify · Learn')
st.caption('Read from the results files written by evaluate_ai.py, evaluate_duplicates.py, evaluate_predict.py and simulate_journeys.py. Rerun those scripts to refresh.')
def _load(name):
    p = _Path(__file__).with_name(name)
    return _json.loads(p.read_text(encoding='utf-8')) if p.exists() else None
_c, _d, _p, _j = _load('classifier_results.json'), _load('duplicate_results.json'), _load('predict_results.json'), _load('journey_results.json')
_perf = []
if _c:
    a = _c['all_test_cases']
    _perf += [dict(stage='Analyze', test=f"Incident type, {a['keyword_rules']['cases']} held-out test reports", baseline=a['keyword_rules']['kind_accuracy'], civicsync=a['trained_model']['kind_accuracy'])]
    for name, x in (_c.get('external') or {}).items():
        _perf.append(dict(stage='Analyze', test=f"Incident type, {x['cases']} texts: {name}", baseline=x['keyword_rules']['kind_accuracy'], civicsync=x['trained_model']['kind_accuracy']))
if _d:
    t = _d['test']; _perf.append(dict(stage='Analyze', test=f"Duplicates found, {t['pairs']} hand-written pairs (recall)", baseline=t['old_rule']['recall'], civicsync=t['new_detector']['recall']))
if _p:
    _perf.append(dict(stage='Predict', test=f"Real {_p['test_year']} 311 requests closed inside the window (target ~0.8)", baseline=_p['overall_coverage']['synthetic'], civicsync=_p['overall_coverage']['real_311']))
if _j:
    _perf += [dict(stage='Detect', test='Emergencies flagged (simulation)', baseline=None, civicsync=_j['detect']['emergencies_flagged']),
              dict(stage='Analyze', test='Duplicate precision (simulation)', baseline=None, civicsync=_j['analyze']['duplicate_precision']),
              dict(stage='Inform', test='Status changes with a visible update (simulation)', baseline=None, civicsync=_j['inform']['status_changes_with_visible_update']),
              dict(stage='Verify', test='Failed repairs reopened (simulation)', baseline=None, civicsync=_j['verify']['failed_repairs_reopened'])]
if _perf:
    st.dataframe(pd.DataFrame(_perf), use_container_width=True)
    st.caption('Baseline = the simpler method CivicSync replaced (keyword rules, exact-address matching, made-up repair history). Hand-written test sets were written by the project team; simulation results test system behavior, not real-world accuracy.')
else: st.write('No results files yet. Run the evaluation scripts listed above.')
if _p:
    st.subheader('Predict: repair windows tested on real St. Louis outcomes')
    st.dataframe(pd.DataFrame([dict(type=k, test_requests=v['test_requests'], median_actual_days=v['median_actual_days'],
        synthetic_window_days=v['synthetic']['window_days'] if v['synthetic'] else None, synthetic_coverage=v['synthetic']['coverage'] if v['synthetic'] else None,
        real_window_days=v['real_311']['window_days'] if v['real_311'] else None, real_coverage=v['real_311']['coverage'] if v['real_311'] else None) for k, v in _p['by_type'].items()]), use_container_width=True)

# ---------------- Analyze + Predict: impact priority queue and simulated crews ----------------
st.divider()
st.header('ANALYZE · PREDICT | Priority queue and crew response')
st.caption('Nearby open reports are grouped into incidents, scored for priority from impact (type, emergency wording, number of reports, '
           'estimated households for outages, age), and served by simulated crews in priority order. Crew rosters, positions, travel speed '
           'and work times are assumptions, not a real dispatch feed. See impact.py for every rule.')
with mob.connect() as conn:
    _crews = mob.crews(conn); _an = mob.analysis(conn)
_inc = {}
for a in _an.values(): _inc[a['incident']] = a
_q = sorted(_inc.values(), key=lambda a: (-a['score'], a['incident']))
st.subheader('Crews on shift')
_teams = sorted({c['team'] for c in _crews})
for _col, _team in zip(st.columns(len(_teams)), _teams):
    _col.markdown(f'**{_team}**')
    for c in [c for c in _crews if c['team'] == _team]:
        on = _col.checkbox(c['id'], value=c['on_shift'], key='shift_' + c['id'])
        if on != c['on_shift']:
            with mob.connect() as conn: mob.set_shift(conn, c['id'], on)
            st.rerun()
if not _q: st.write('No open incidents.')
else:
    _desc = {}
    with mob.connect() as conn:
        for x in mob.all_reports(conn): _desc[x['id']] = x
    st.dataframe(pd.DataFrame([dict(
        priority=a['level'], score=a['score'], incident=a['incident'][:8], type=a['kind'], reports=a['reports'],
        households=a['households'], team=a['team'], status=a['status'], crew=a['crew'],
        arrival=None if a['arrival_min'] is None else f"{a['arrival_min'] / 60:.1f} h", work_done=None if not a.get('finish_min') else f"{a['finish_min'] / 60:.1f} h",
        first_report=_desc[a['ids'][0]]['description'][:60], location=_desc[a['ids'][0]]['location'], why='; '.join(a['reasons']), note=a['note']) for a in _q]),
        use_container_width=True)
    _pts = [dict(lat=a['place']['lat'], lon=a['place']['lon'], size=40 + 4 * a['score'],
                 color={'Critical': '#b91c1c', 'High': '#ea580c', 'Medium': '#ca8a04', 'Low': '#64748b'}[a['level']]) for a in _q if a['place']]
    _pts += [dict(lat=c['lat'], lon=c['lon'], size=60, color='#2563eb') for c in _crews if c['on_shift']]
    if _pts: st.map(pd.DataFrame(_pts), color='color', size='size'); st.caption('Incidents colored by priority (red = Critical); blue = crew bases. Incidents without GPS are not mapped.')
