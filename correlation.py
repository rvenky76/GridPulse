import math,re

def detect(text):
    text=text.lower()
    if re.search(r'power is back|restored|no outage|bill|how to|outlet|streetlight',text): return False
    return bool(re.search(r'power (?:is )?out|no (?:electricity|power)|lights went out|went dark',text))

def distance(a,b):
    p,q=map(math.radians,[a['lat'],b['lat']]); dp=q-p; dl=math.radians(b['lon']-a['lon'])
    return 12742000*math.asin(min(1,math.sqrt(math.sin(dp/2)**2+math.cos(p)*math.cos(q)*math.sin(dl/2)**2)))

def correlate(reports,radius=500,minutes=30):
    rows=[dict(x) for x in reports if detect(x['text'])]; parent=list(range(len(rows)))
    def root(i):
        while parent[i]!=i: parent[i]=parent[parent[i]]; i=parent[i]
        return i
    for i,a in enumerate(rows):
        if a['lat'] is None or a['lon'] is None: continue
        for j in range(i):
            b=rows[j]
            if b['lat'] is None or b['lon'] is None: continue
            if abs((a['time']-b['time']).total_seconds())<=minutes*60 and distance(a,b)<=radius: parent[root(i)]=root(j)
    for i,a in enumerate(rows):
        a['incident']='Review' if a['lat'] is None or a['lon'] is None else f'C{root(i)}'
    return rows
