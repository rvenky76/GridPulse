from simulation import simulate,validate
from prediction import predict
from correlation import correlate
for s in ['mixed','nearby','widespread','delayed','missing']:
    for seed in [42,43,44]:
        h,r,c,t,truth,conditions=simulate(seed,s); g=correlate(r); p=predict(h,g,c,t)
        print(s,seed,validate(p,g,truth,c,conditions,t)[1])
