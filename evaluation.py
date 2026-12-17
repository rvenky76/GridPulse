from itertools import combinations
from correlation import detect,correlate

def scores(tp,fp,fn):
    p=tp/(tp+fp) if tp+fp else 0; r=tp/(tp+fn) if tp+fn else 0
    return dict(precision=p,recall=r,f1=2*p*r/(p+r) if p+r else 0)

def evaluate(reports,groups):
    d=scores(sum(detect(x['text']) and x['truth'] is not None for x in reports),sum(detect(x['text']) and x['truth'] is None for x in reports),sum(not detect(x['text']) and x['truth'] is not None for x in reports))
    predicted={x['report_id']:x['incident'] for x in groups if x['incident']!='Review'}
    tp=fp=fn=0
    for a,b in combinations(reports,2):
        actual=a['truth'] is not None and a['truth']==b['truth']; pa=predicted.get(a['report_id']); pb=predicted.get(b['report_id']); same=pa is not None and pa==pb
        tp+=actual and same; fp+=same and not actual; fn+=actual and not same
    return {'detection':d,'grouping':scores(tp,fp,fn),'merge_rate':fp/(tp+fp) if tp+fp else 0,'split_rate':fn/(tp+fn) if tp+fn else 0}

if __name__=='__main__':
    from data_generator import generate
    for s in ['mixed','nearby','widespread','delayed','missing']:
        for seed in [42,43,44]:
            _,r=generate(seed,s); print(s,seed,evaluate(r,correlate(r)))
