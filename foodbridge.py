"""Deterministic, capacity-constrained food rescue planning. No external dependencies."""
from dataclasses import dataclass
from collections import defaultdict
import json

class InputError(ValueError): pass

def integer(value, label, low=0, high=1000000):
    if type(value) is not int or not low <= value <= high:
        raise InputError(f'{label}: expected integer from {low} to {high}')
    return value

def records(data, key, max_size=100):
    value=data.get(key)
    if not isinstance(value,list) or len(value)>max_size or any(not isinstance(x,dict) for x in value):
        raise InputError(f'{key}: expected at most {max_size} objects')
    return value

def identifier(x):
    v=x.get('id')
    if not isinstance(v,str) or not v.strip() or len(v)>80: raise InputError('invalid id')
    return v

def flag(x,key):
    v=x.get(key,False)
    if type(v) is not bool: raise InputError(f'{key}: expected boolean')
    return v

@dataclass
class Edge:
    to:int
    rev:int
    cap:int
    cost:int
    initial:int

class Network:
    def __init__(self,n): self.g=[[] for _ in range(n)]
    def add(self,u,v,cap,cost):
        a=Edge(v,len(self.g[v]),cap,cost,cap)
        b=Edge(u,len(self.g[u]),0,-cost,0)
        self.g[u].append(a); self.g[v].append(b); return a
    def solve(self,s,t):
        # Successive shortest augmenting paths; Bellman-Ford handles negative residual costs.
        flow=cost=0; n=len(self.g)
        while True:
            dist=[float('inf')]*n; prev=[None]*n; dist[s]=0
            for _ in range(n-1):
                changed=False
                for u,edges in enumerate(self.g):
                    if dist[u]==float('inf'): continue
                    for j,e in enumerate(edges):
                        if e.cap and dist[u]+e.cost<dist[e.to]:
                            dist[e.to]=dist[u]+e.cost; prev[e.to]=(u,j); changed=True
                if not changed: break
            if prev[t] is None: return flow,cost
            amount=10**15; v=t
            while v!=s:
                u,j=prev[v]; amount=min(amount,self.g[u][j].cap); v=u
            v=t
            while v!=s:
                u,j=prev[v]; e=self.g[u][j]; e.cap-=amount; self.g[v][e.rev].cap+=amount; v=u
            flow+=amount; cost+=amount*dist[t]

def plan(data):
    if not isinstance(data,dict): raise InputError('expected JSON object')
    donors=records(data,'donations',40); recipients=records(data,'recipients',40); routes=records(data,'routes',1600)
    buffer=integer(data.get('buffer_minutes',15),'buffer_minutes',0,1440)
    def parse_d(x):
        d=dict(id=identifier(x),meals=integer(x.get('meals'),'meals',1,100000),ready=integer(x.get('ready'),'ready',0,10080),expires=integer(x.get('expires'),'expires',0,10080),cold=flag(x,'cold'))
        if d['expires']<d['ready']: raise InputError('expiry precedes readiness')
        return d
    def parse_r(x):
        r=dict(id=identifier(x),capacity=integer(x.get('capacity'),'capacity',0,100000),opens=integer(x.get('opens'),'opens',0,10080),closes=integer(x.get('closes'),'closes',0,10080),cold=flag(x,'cold'))
        if r['closes']<r['opens']: raise InputError('closing precedes opening')
        return r
    ds=sorted(map(parse_d,donors),key=lambda x:x['id']); rs=sorted(map(parse_r,recipients),key=lambda x:x['id'])
    di={x['id']:i for i,x in enumerate(ds)}; ri={x['id']:i for i,x in enumerate(rs)}
    if len(di)!=len(ds) or len(ri)!=len(rs): raise InputError('duplicate donation or recipient id')
    n=len(ds); m=len(rs); source=n+m; sink=source+1; g=Network(sink+1)
    for i,d in enumerate(ds): g.add(source,i,d['meals'],0)
    for j,r in enumerate(rs): g.add(n+j,sink,r['capacity'],0)
    links=[]; excluded=[]; seen=set()
    for route in routes:
        a=route.get('donation'); b=route.get('recipient')
        if not isinstance(a,str) or not isinstance(b,str) or a not in di or b not in ri: raise InputError('unknown route endpoint')
        if (a,b) in seen: raise InputError('duplicate route')
        seen.add((a,b)); minutes=integer(route.get('minutes'),'minutes',0,1440); refrigerated=flag(route,'refrigerated')
        d=ds[di[a]]; r=rs[ri[b]]; depart=max(d['ready'],r['opens']-minutes); arrive=depart+minutes
        reason=None
        if d['cold'] and not (refrigerated and r['cold']): reason='cold-chain requirement not satisfied'
        elif arrive>r['closes']: reason='recipient closed'
        elif arrive+buffer>d['expires']: reason='insufficient time before expiry'
        if reason: excluded.append(dict(donation=a,recipient=b,reason=reason)); continue
        links.append((a,b,minutes,depart,arrive))
    edges=[]
    for a,b,minutes,depart,arrive in sorted(links):
        d=ds[di[a]]; r=rs[ri[b]]
        e=g.add(di[a],n+ri[b],min(d['meals'],r['capacity']),minutes)
        edges.append((a,b,minutes,depart,arrive,e))
    total,cost=g.solve(source,sink); allocations=[]; used=defaultdict(int); received=defaultdict(int)
    for a,b,minutes,depart,arrive,e in edges:
        amount=e.initial-e.cap
        if amount:
            allocations.append(dict(donation=a,recipient=b,meals=amount,depart=depart,arrive=arrive,travel_minutes=minutes))
            used[a]+=amount; received[b]+=amount
    return dict(allocated_meals=total,unallocated_meals=sum(d['meals'] for d in ds)-total,meal_travel_minutes=cost,allocations=allocations,unallocated=[dict(donation=d['id'],meals=d['meals']-used[d['id']]) for d in ds if d['meals']>used[d['id']]],unfilled=[dict(recipient=r['id'],meals=r['capacity']-received[r['id']]) for r in rs if r['capacity']>received[r['id']]],excluded_routes=sorted(excluded,key=lambda x:(x['donation'],x['recipient'])))

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('input'); args=p.parse_args()
    try:
        with open(args.input,encoding='utf8') as f: print(json.dumps(plan(json.load(f)),indent=2))
    except (ValueError,OSError) as exc: p.exit(2,f'Error: {exc}\n')
