import unittest,itertools,random
from fastapi.testclient import TestClient
from rounding import *
from app import app
class TestRounding(unittest.TestCase):
    def test_half_up(self):
        for n in range(1000): self.assertEqual(rounded(n),oracle(n))
    def test_cells_exhaustive(self):
        for c in range(5):
            lo,hi=cell(c)
            self.assertEqual(list(range(lo,hi+1)),[i for i in range(550) if oracle(i)==c])
    def test_zero(self): self.assertEqual(cell(0),(0,49))
    def test_exact_boundaries(self): self.assertEqual((rounded(49),rounded(50),rounded(149),rounded(150)),(0,1,1,2))
    def test_negative(self):
        with self.assertRaises(ValueError):rounded(-1)
    def test_float(self):
        with self.assertRaises(ValueError):rounded(5.0)
    def test_bool(self):
        with self.assertRaises(ValueError):rounded(True)
    def test_supported_nonadditive(self):
        r=check([Line("A",1,50,50),Line("B",1,50,50)],1,["A","B"])
        self.assertEqual(r["status"],"SUPPORTED");self.assertFalse(r["exact_match"])
    def test_batch_conflict(self):
        r=check([Line("A",1,50,50),Line("B",1,50,50)],2,["A","B"])
        self.assertEqual(r["status"],"CONTRADICTION");self.assertTrue(r["exact_match"])
    def test_offset(self):
        r=check([Line("A",2,100,100),Line("B",0,100,100)],2,["A","B"])
        self.assertEqual(r["conflicting_keys"],["A","B"]);self.assertTrue(r["exact_match"])
    def test_missing_reference(self):
        r=check([Line("A",1)],1,["A"]);self.assertEqual(r["status"],"HOLD_REFERENCE");self.assertTrue(r["rounding_feasible"])
    def test_range_supported(self):
        self.assertEqual(check([Line("A",1,90,110)],1,["A"])["status"],"SUPPORTED")
    def test_range_partial(self):
        self.assertEqual(check([Line("A",1,40,110)],1,["A"])["status"],"HOLD_REFERENCE")
    def test_range_disjoint(self):
        self.assertEqual(check([Line("A",1,150,160)],1,["A"])["status"],"CONTRADICTION")
    def test_sum_range_partial(self):
        r=check([Line("A",1,100,140),Line("B",1,100,140)],2,["A","B"])
        self.assertEqual(r["status"],"HOLD_REFERENCE")
    def test_impossible_without_ref(self):
        self.assertEqual(check([Line("A",1)],3,["A"])["status"],"CONTRADICTION")
    def test_missing_inventory(self):
        r=check([Line("A",1)],1,["A","B"]);self.assertIsNone(r["rounding_feasible"]);self.assertEqual(r["status"],"HOLD_INVENTORY")
    def test_unexpected(self):self.assertEqual(check([Line("A",1)],1,["B"])["unexpected_keys"],["A"])
    def test_duplicate(self):
        with self.assertRaises(ValueError):check([Line("A",1),Line("A",1)],2,["A"])
    def test_duplicate_inventory(self):
        with self.assertRaises(ValueError):check([Line("A",1)],1,["A","A"])
    def test_half_reference(self):
        with self.assertRaises(ValueError):check([Line("A",1,100)],1,["A"])
    def test_reversed(self):
        with self.assertRaises(ValueError):check([Line("A",1,120,100)],1,["A"])
    def test_exhaustive_oracle(self):
        rnd=random.Random(84)
        for _ in range(300):
            refs=[(rnd.randrange(0,240),rnd.randrange(0,10)) for i in range(3)]
            lines=[Line(str(i),rnd.randrange(0,4),a,a+b) for i,(a,b) in enumerate(refs)]
            total=rnd.randrange(0,9)
            answers=[all(oracle(t)==x.cents for t,x in zip(comb,lines)) and oracle(sum(comb))==total for comb in itertools.product(*(range(x.low,x.high+1) for x in lines))]
            r=check(lines,total,[x.key for x in lines])
            self.assertEqual(r["rounding_feasible"],any(answers))
            self.assertEqual(r["status"]=="SUPPORTED",all(answers))
            if r["witness"] is not None:
                ticks=[x["ticks"] for x in r["witness"]]
                self.assertEqual(oracle(sum(ticks)),total)
                self.assertTrue(all(x.low<=t<=x.high and oracle(t)==x.cents for t,x in zip(ticks,lines)))
    def test_shared_source(self):
        f=fixture(0,0,"shared_bad_reference");self.assertFalse(f["truth_correct"])
        self.assertEqual(check([Line(**x) for x in f["lines"]],f["batch_cents"],f["expected_keys"])["status"],"SUPPORTED")
    def test_fixture_repeatable(self):self.assertEqual(fixture(3,4,"valid"),fixture(3,4,"valid"))
    def test_benchmark(self):
        b=evaluate(2,4)["scenarios"];self.assertEqual(b["valid"]["SUPPORTED"],8);self.assertEqual(b["batch_cent_error"]["CONTRADICTION"],8);self.assertEqual(b["shared_bad_reference"]["supported_false_pass"],8)
class TestAPI(unittest.TestCase):
    def setUp(self): self.c=TestClient(app)
    def test_static(self):
        for path in ["/","/style.css","/ui.js","/docs"]: self.assertEqual(self.c.get(path).status_code,200)
    def test_end_to_end(self):
        f=self.c.get("/api/fixture?scenario=valid").json()
        r=self.c.post("/api/reconcile",json=f)
        self.assertEqual(r.status_code,200);self.assertEqual(r.json()["status"],"SUPPORTED")
    def test_api_invalid(self):
        f=self.c.get("/api/fixture").json();f["lines"][0]["cents"]=1.2
        self.assertEqual(self.c.post("/api/reconcile",json=f).status_code,422)
    def test_api_invalid_scenario(self):self.assertEqual(self.c.get("/api/fixture?scenario=bogus").status_code,422)
    def test_export(self):
        f=self.c.get("/api/fixture").json();r=self.c.post("/api/export",json=f)
        self.assertEqual(r.status_code,200);self.assertIn("SUPPORTED",r.text)
    def test_csv_escape(self):
        r=self.c.post("/api/export",json={"batch_cents":1,"expected_keys":["=x"],"lines":[{"key":"=x","cents":1,"low":100,"high":100}]})
        self.assertIn("'=x",r.text)
    def test_benchmark_endpoint(self):self.assertEqual(self.c.get("/api/benchmark").json()["scenario_batches"],28000)
if __name__=="__main__":unittest.main()
