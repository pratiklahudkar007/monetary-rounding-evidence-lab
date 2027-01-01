"""Exact discrete rounding reconciliation. Synthetic, non-negative amounts only."""
from dataclasses import dataclass, asdict
from random import Random
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
import json

TICKS=100  # 1/100 of a cent; 1/10000 of a two-decimal currency unit
MAX_CENTS=10**10
SCENARIOS=("valid","batch_cent_error","offset_line_errors","no_reference","interval_reference","shared_bad_reference","missing_line")

def natural(x, ceiling=MAX_CENTS*TICKS):
    if type(x) is not int or not 0<=x<=ceiling:
        raise ValueError("Expected a nonnegative bounded integer")
    return x

def rounded(ticks):
    """Half-up, nonnegative, integer grid."""
    return (natural(ticks)+50)//100

def cell(cents):
    c=natural(cents,MAX_CENTS)
    return max(0,100*c-50),100*c+49

@dataclass(frozen=True)
class Line:
    key: str
    cents: int
    low: int|None=None
    high: int|None=None

def check(lines, batch_cents, expected_keys):
    """Independent per-line integer intervals, exact sums, no hidden correlations."""
    target=cell(batch_cents)
    if not 1<=len(expected_keys)<=200 or len(lines)>200:
        raise ValueError("1 to 200 expected lines; maximum 200 submitted")
    if any(type(k) is not str or not k.strip() or len(k)>80 for k in expected_keys):
        raise ValueError("Invalid inventory key")
    if len(set(expected_keys))!=len(expected_keys):
        raise ValueError("Duplicate inventory key")
    keys=[x.key for x in lines]
    if len(keys)!=len(set(keys)):
        raise ValueError("Duplicate submitted key")
    if any(type(k) is not str or not k.strip() or len(k)>80 for k in keys):
        raise ValueError("Invalid submitted key")
    missing=sorted(set(expected_keys)-set(keys))
    unexpected=sorted(set(keys)-set(expected_keys))
    sum_display=sum(natural(x.cents,MAX_CENTS) for x in lines)
    line_details=[]; independent=True; fully_consistent=True
    source_l=source_h=possible_l=possible_h=0
    conflicts=[]
    for x in lines:
        a,b=cell(x.cents)
        if (x.low is None)!=(x.high is None):
            raise ValueError("Provide both reference endpoints or neither")
        if x.low is None:
            lo,hi=a,b; independent=False
        else:
            lo,hi=natural(x.low),natural(x.high)
            if lo>hi: raise ValueError("Reference endpoints reversed")
        l,h=max(a,lo),min(b,hi)
        if l>h: conflicts.append(x.key)
        if lo<a or hi>b: fully_consistent=False
        source_l+=lo; source_h+=hi; possible_l+=l; possible_h+=h
        line_details.append({"key":x.key,"display_cents":x.cents,"rounding_cell":[a,b],"reference_ticks":None if x.low is None else [lo,hi],"intersection":None if l>h else [l,h]})
    incomplete=bool(missing or unexpected)
    feasible=(not incomplete and not conflicts and max(possible_l,target[0])<=min(possible_h,target[1]))
    robust=feasible and independent and fully_consistent and target[0]<=source_l<=source_h<=target[1]
    status="HOLD_INVENTORY" if incomplete else "CONTRADICTION" if not feasible else "SUPPORTED" if robust else "HOLD_REFERENCE"
    witness=None
    if feasible:
        # Construct one exact feasible assignment. This is possibility, NOT source evidence.
        total=max(possible_l,target[0]); extra=total-possible_l; witness=[]
        for row in line_details:
            l,h=row["intersection"]; p=min(extra,h-l); extra-=p
            witness.append({"key":row["key"],"ticks":l+p})
        assert extra==0
    return {"status":status,"rounding_feasible":feasible if not incomplete else None,
            "display_sum_cents":sum_display,"batch_cents":batch_cents,"delta_cents":batch_cents-sum_display,
            "exact_match":sum_display==batch_cents,"one_cent_tolerance":abs(batch_cents-sum_display)<=1,
            "missing_keys":missing,"unexpected_keys":unexpected,"conflicting_keys":conflicts,
            "batch_cell_ticks":list(target),"candidate_sum_ticks":None if incomplete or conflicts else [possible_l,possible_h],
            "reference_sum_ticks":None if incomplete or not independent else [source_l,source_h],
            "lines":line_details,"witness":witness}

def oracle(t):
    return int((Decimal(t)/Decimal(100)).quantize(Decimal("1"),rounding=ROUND_HALF_UP))

def fixture(seed,index,kind):
    if kind not in SCENARIOS: raise ValueError("Unknown scenario")
    rnd=Random(seed*100003+index)
    n=rnd.randint(3,22)
    truth=[rnd.randint(500,900000) for _ in range(n)]
    values=[oracle(t) for t in truth]
    batch=oracle(sum(truth))
    refs=[(t,t) for t in truth]
    if kind=="batch_cent_error": batch+=1
    elif kind=="offset_line_errors": values[0]+=1; values[1]-=1
    elif kind=="no_reference": refs=[(None,None)]*n
    elif kind=="interval_reference": refs=[(max(0,t-65),t+65) for t in truth]
    elif kind=="shared_bad_reference":
        # An upstream reference shares the same incorrect data as the report.
        refs[0]=(truth[0]+100,truth[0]+100)
        values[0]=oracle(truth[0]+100); batch=oracle(sum(truth)+100)
    ids=[f"L{i+1:03}" for i in range(n)]
    lines=[Line(k,c,*r) for k,c,r in zip(ids,values,refs)]
    if kind=="missing_line": lines=lines[:-1]
    is_correct=(len(lines)==len(truth) and batch==oracle(sum(truth)) and all(x.cents==oracle(t) for x,t in zip(lines,truth)))
    return {"id":f"S{seed:03}-{index:03}-{kind}","scenario":kind,"lines":[asdict(x) for x in lines],"expected_keys":ids,"batch_cents":batch,"truth_correct":is_correct}

def evaluate(seed_count=40,cases_per_seed=100):
    accum=defaultdict(lambda:defaultdict(int))
    for seed in range(seed_count):
        for i in range(cases_per_seed):
            for kind in SCENARIOS:
                f=fixture(seed,i,kind)
                result=check([Line(**x) for x in f["lines"]],f["batch_cents"],f["expected_keys"])
                row=accum[kind]; row["batches"]+=1; row["lines"]+=len(f["lines"])
                row["truth_correct"]+=f["truth_correct"]
                row[result["status"]]+=1
                for name,p in [("exact",result["exact_match"]),("tolerance",result["one_cent_tolerance"]),("feasible",result["rounding_feasible"] is True),("supported",result["status"]=="SUPPORTED")]:
                    row[name+"_pass"]+=p
                    row[name+"_false_pass"]+=p and not f["truth_correct"]
                    row[name+"_correct_held"]+=(not p) and f["truth_correct"]
    return {"seeds":seed_count,"paired_cases_per_seed":cases_per_seed,"scenario_batches":seed_count*cases_per_seed*len(SCENARIOS),"scenarios":{k:dict(v) for k,v in accum.items()}}

if __name__=="__main__":
    print(json.dumps(evaluate(),indent=2))
