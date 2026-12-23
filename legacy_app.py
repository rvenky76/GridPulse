import streamlit as st
import pandas as pd
from correlation import correlate
from evaluation import evaluate
from prediction import predict
from simulation import simulate,validate
st.set_page_config(page_title='GridPulse',layout='wide')
st.title('GridPulse | Detect + Correlate + Predict + Communicate + Learn')
st.caption('Synthetic prototype only. Crew arrival is not power restoration.')
scenario=st.sidebar.selectbox('Scenario',['mixed','nearby','widespread','delayed','missing'])
seed=st.sidebar.number_input('Random seed',0,9999,42)
radius=st.sidebar.slider('Radius (meters)',100,1500,500,50)
window=st.sidebar.slider('Time window (minutes)',5,90,30,5)
rate=st.sidebar.slider('Assumed reporting fraction',.1,1.,.5,.05)
speed=st.sidebar.slider('Assumed crew speed (km/h)',10,60,35)
delay=st.sidebar.slider('Dispatch delay (minutes)',0,30,5)
homes,reports,crews,as_of,truth,conditions=simulate(seed,scenario)
groups=correlate(reports,radius,window)
# Strip labels before prediction.
clean=[{k:v for k,v in r.items() if k!='truth'} for r in groups]
pred=predict(homes,clean,crews,as_of,rate,speed,delay)
rows,metrics=validate(pred,groups,truth,crews,conditions,as_of)
base=evaluate(reports,groups)
passed=base['detection']['precision']>=.95 and base['detection']['recall']>=.95 and base['grouping']['f1']>=.90 and base['merge_rate']<=.05 and base['split_rate']<=.05
if not passed: st.warning('Milestone 1 quality gate failed. Predictions are experimental.')
for col,(label,value) in zip(st.columns(4),[('Accounts',len(homes)),('Detected incidents',len(pred)),('Assigned crews',sum(p['crew'] is not None for p in pred)),('Validation coverage',f"{metrics['coverage']:.0%}")]): col.metric(label,value)
st.caption(f'Simulated observation time: {as_of}')
st.subheader('Incident priorities and crew arrival estimates')
st.dataframe(pd.DataFrame(pred),hide_index=True)
points=pd.DataFrame(homes)[['lat','lon']].assign(color='#9ca3af',size=12)
for records,color,size in [(clean,'#ea580c',45),(pred,'#dc2626',110),(crews,'#2563eb',100)]:
    if records: points=pd.concat([points,pd.DataFrame(records)[['lat','lon']].dropna().assign(color=color,size=size)],ignore_index=True)
st.map(points,color='color',size='size')
st.caption('Gray: households | Orange: reports | Red: incident centers | Blue: crews')
st.subheader('Prediction validation (synthetic only)'); st.json(metrics); st.dataframe(pd.DataFrame(rows),hide_index=True)
st.caption('MAE excludes ambiguous or unmatched clusters; ETA compares travel to the predicted incident center under hidden simulated conditions.')
st.subheader('Milestone 1 validation'); st.json(base)
st.subheader('Reports requiring location review'); st.dataframe(pd.DataFrame([r for r in clean if r['incident']=='Review']))

from communication import message, recipients, append_history, STATUSES, CHANNELS
st.subheader('Milestone 3 | Resident communications')
st.caption('Preview only. All statuses are simulated operator inputs; nothing is sent. SMS previews may span multiple segments.')
if not passed:
    st.warning('Correlation quality gate failed: household-specific previews and numerical estimates are disabled.')
if pred:
    selected=st.selectbox('Incident to communicate',[p['incident'] for p in pred])
    incident=next(p for p in pred if p['incident']==selected)
    status=st.selectbox('Simulated operator status',STATUSES)
    channel=st.radio('Channel',CHANNELS,horizontal=True)
    audience=st.selectbox('Audience',[None]+(recipients(clean,selected) if passed else []),format_func=lambda x: 'General incident update' if x is None else str(x))
    confirmed=st.checkbox('Simulate explicit utility confirmation of restoration',disabled=status!='Restored' or not passed)
    if status=='Restored' and not passed:
        st.info('Restoration preview blocked until incident correlation passes the quality gate.')
    else:
        try:
            record=message(incident,status,channel,as_of,audience,confirmed,passed)
            if record['subject']: st.write(record['subject'])
            st.code(record['body'],language=None)
            if channel=='SMS': st.caption(f"{len(record['body'])} characters; preview only")
            if st.button('Save simulated update'):
                append_history(st.session_state.setdefault('communication_history',[]),record)
        except ValueError as exc: st.info(str(exc))
else: st.info('No detected incidents available for communication.')
history=st.session_state.get('communication_history',[])
if history:
    st.subheader('Session communication history')
    st.dataframe(pd.DataFrame(history),hide_index=True)
    st.download_button('Export simulated history',pd.DataFrame(history).to_csv(index=False),'communication_history.csv','text/csv')
    if st.button('Clear session history'): st.session_state['communication_history']=[]; st.rerun()

from learning import experiment
st.subheader('Milestone 4 | Offline learning and validation')
st.caption('Fixed baseline settings; independent training and holdout seeds. Calibration is evaluated offline and does not change live predictions or communications.')
@st.cache_data
def learning_results():
    return experiment()
if st.button('Run learning benchmark'):
    st.session_state['learning_result']=learning_results()
if 'learning_result' in st.session_state:
    result=st.session_state['learning_result']
    st.json({k:v for k,v in result.items() if k not in ('scenarios','grouping_runs')})
    chart=pd.DataFrame({k:{'Baseline':result['baseline'][k]['mae'],'Calibrated':result['calibrated'][k]['mae']} for k in ('households','eta')})
    for k in chart.columns:
        st.caption('Household MAE (households)' if k=='households' else 'Crew arrival MAE (minutes)')
        st.bar_chart(chart[[k]])
    st.json(result['scenarios'])
    st.dataframe(pd.DataFrame(result['grouping_runs']))
    import json
    st.download_button('Export learning results',json.dumps(result,indent=2),'learning_results.json','application/json')
