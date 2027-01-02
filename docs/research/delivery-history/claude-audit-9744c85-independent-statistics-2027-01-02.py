"""Independent implementation written from addendum sec 2, not from Codex's module.

Run: python THIS_FILE PATH_TO_9744c85_CHECKOUT
"""
import json, math, random, sys
import numpy as np
sys.path.insert(0, sys.argv[1])
from alphaos.stats import explore1_math as m
SE={'H-EXP1-A':20261116,'H-EXP1-POOL':20261117,'H-EXP1-IC-EVAL':20261118}
def boot(pairs,q):
    G=len(pairs);K=-(-G//5);d=np.random.Generator(np.random.PCG64(SE[q])).integers(0,G,size=(10000,K))
    th=sum(s for s,_ in pairs)/sum(n for _,n in pairs);c=v=0
    for row in d.tolist():
        idx=[(b+o)%G for b in row for o in range(5)][:G]
        n=sum(pairs[i][1] for i in idx)
        if not n: continue
        v+=1; t=sum(pairs[i][0] for i in idx)/n
        c+= abs(t-th)>=abs(th) if q.endswith('POOL') else (t-th)>=th
    return th,(1+c)/(v+1),v
fx=json.load(open(sys.argv[1]+'/tests/fixtures/explore1_vectors.json'))
for q in SE:
    f=fx[q]; r=boot([tuple(p) for p in f['pairs']],q); a=m.bootstrap(f['pairs'],q)
    print('vector',q,len(f['pairs']),'indep',r,'codex',a,'match',abs(r[0]-a[0])<1e-12 and r[1:]==a[1:] and abs(r[1]-f['p'])<1e-12)
rng=random.Random(7);bad=0
for k in range(9):
    q=list(SE)[k%3];G=rng.choice([20,37,46,65])
    pairs=[(0.,0) if rng.random()<.5 else (lambda n:(sum(rng.gauss(.003,.05) for _ in range(n)),n))(rng.randint(1,4)) for _ in range(G)]
    r,a=boot(pairs,q),m.bootstrap(pairs,q); bad+=not(abs(r[0]-a[0])<1e-12 and r[1:]==a[1:])
print('random bootstrap mismatches',bad,'of 9')
def rk(v): return [sum(x<y for x in v)+(sum(x==y for x in v)+1)/2 for y in v]
def score(o,c): return {'propose':1000+c,'watch':500,'reject':1-c}[o]
bad=0
for _ in range(3000):
    n=rng.randint(10,14); rows=[dict(opinion=rng.choice(['propose','watch','reject']),confidence=rng.choice([0,.1,.5,.88,1,rng.random()]),r=rng.choice([0.,.01,rng.gauss(0,.05)])) for _ in range(n)]
    x=rk([score(r['opinion'],r['confidence']) for r in rows]);y=rk([r['r'] for r in rows])
    if len(set(x))<2 or len(set(y))<2: continue
    bad+=abs(float(np.corrcoef(x,y)[0,1])-m.spearman(rows))>1e-12
print('spearman mismatches',bad,'of ~3000')
bad=0
for _ in range(300):
    days=[f'D{i}' for i in range(6)];rows=[]
    for d in days:
        np_=rng.randint(0,4)
        rows+=[dict(question='H-EXP1-POOL',D=d,direction='long',r=rng.gauss(0,.05),b=.01) for _ in range(np_)]
        if np_: rows+=[dict(question='H-EXP1-A',D=d,direction=rng.choice(['long','short']),r=rng.gauss(0,.05),b=.01) for _ in range(rng.randint(0,3))]
    got=m.series(days,rows)
    for i,d in enumerate(days):
        P=[r for r in rows if r['D']==d and r['question'].endswith('POOL')];A=[r for r in rows if r['D']==d and r['question'].endswith('-A')]
        p=sum(r['r'] for r in P)/len(P) if P else 0
        a=sum((1 if r['direction']=='long' else -1)*(r['r']-r['b'])-(p-r['b']) for r in A)
        bad+=abs(got['H-EXP1-A'][i][0]-a)>1e-12 or got['H-EXP1-A'][i][1]!=len(A) or abs(got['H-EXP1-POOL'][i][0]-sum(r['r']-r['b'] for r in P))>1e-12
print('series mismatches',bad,'of 1800')
# BH, by brute-force definition: adjusted_i = min over j with p_j>=p_i of p_j*3/#{p_k<=p_j}
bad=0;orig=m.bootstrap
for _ in range(2000):
    ps=dict(zip(SE,[rng.choice([.001,.02,.03,.04,.05,.0500001,.06,.2,1]) for _ in SE]))
    m.bootstrap=lambda pairs,q:(.1,ps[q],10000)
    res=m.family({q:[(1.,20)]*20 for q in SE})
    for q in SE:
        adj=min(1,min(ps[j]*3/sum(ps[k]<=ps[j] for k in SE) for j in SE if ps[j]>=ps[q]))
        bad+=abs(res[q]['adjusted_p']-adj)>1e-12 or (res[q]['verdict']=='supported')!=(ps[q]<=.05 and adj<=.1)
print('BH/verdict mismatches',bad,'of 6000')
