import itertools, random, unittest
from foodbridge import plan, InputError

def dataset(supply=(2,2), demand=(2,2), costs=(1,2,3,4)):
    return dict(buffer_minutes=0,donations=[dict(id=f'd{i}',meals=x,ready=0,expires=100) for i,x in enumerate(supply)],recipients=[dict(id=f'r{i}',capacity=x,opens=0,closes=100) for i,x in enumerate(demand)],routes=[dict(donation=f'd{i}',recipient=f'r{j}',minutes=costs[i*2+j]) for i in range(2) for j in range(2)])

class TestPlan(unittest.TestCase):
    def test_optimal_reroute(self):
        d=dataset((1,1),(1,1),(1,2,2,90)); p=plan(d)
        self.assertEqual((p['allocated_meals'],p['meal_travel_minutes']),(2,4))
    def test_brute_force_oracle(self):
        rng=random.Random(19)
        for _ in range(120):
            s=tuple(rng.randint(1,3) for _ in range(2)); d=tuple(rng.randint(0,3) for _ in range(2)); c=tuple(rng.randint(0,9) for _ in range(4))
            feasible=[a for a in itertools.product(range(4),repeat=4) if a[0]+a[1]<=s[0] and a[2]+a[3]<=s[1] and a[0]+a[2]<=d[0] and a[1]+a[3]<=d[1]]
            best=min((-sum(a),sum(x*y for x,y in zip(a,c))) for a in feasible)
            p=plan(dataset(s,d,c)); self.assertEqual((-p['allocated_meals'],p['meal_travel_minutes']),best)
    def test_cold(self):
        d=dataset(); d['donations'][0]['cold']=True
        self.assertEqual(plan(d)['allocated_meals'],2)
        d['recipients'][0]['cold']=True; d['routes'][0]['refrigerated']=True
        self.assertEqual(plan(d)['allocated_meals'],4)
    def test_expiry_and_buffer(self):
        d=dataset(); d['buffer_minutes']=10; d['donations'][0]['expires']=9
        self.assertEqual(plan(d)['allocated_meals'],2)
    def test_wait_until_open(self):
        d=dataset(); d['recipients'][0]['opens']=20
        for a in plan(d)['allocations']:
            if a['recipient']=='r0': self.assertGreaterEqual(a['arrive'],20)
    def test_closed(self):
        d=dataset(); d['recipients'][0]['closes']=0
        self.assertEqual(plan(d)['allocated_meals'],2)
    def test_no_routes(self):
        d=dataset(); d['routes']=[]; self.assertEqual(plan(d)['unallocated_meals'],4)
    def test_deterministic(self):
        d=dataset(); p=plan(d); d['routes'].reverse(); d['donations'].reverse(); self.assertEqual(plan(d),p)
    def test_invalid(self):
        for field,value in [('meals',-1),('meals',True),('expires',-1),('cold','yes')]:
            d=dataset(); d['donations'][0][field]=value
            with self.assertRaises(InputError): plan(d)
    def test_duplicate(self):
        d=dataset(); d['routes'].append(d['routes'][0]); self.assertRaises(InputError,plan,d)
    def test_unknown(self):
        d=dataset(); d['routes'][0]['recipient']='bad'; self.assertRaises(InputError,plan,d)
    def test_capacity_conservation(self):
        p=plan(dataset((3,3),(1,2))); self.assertEqual(p['allocated_meals'],3); self.assertEqual(p['unallocated_meals'],3)
    def test_empty(self):
        self.assertEqual(plan(dict(donations=[],recipients=[],routes=[]))['allocated_meals'],0)
if __name__=='__main__': unittest.main()
