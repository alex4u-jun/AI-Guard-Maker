import csv
import json
import statistics
from collections import Counter
from pathlib import Path

DATA = Path(__file__).with_name("evaluation-records.csv")
TIME_FIELDS = ("stage1_time", "stage2_time", "rewrite_time", "stage3_time", "total_time")

def percentile(values, p):
    a = sorted(values)
    k = (len(a) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(a) - 1)
    return a[lo] + (a[hi] - a[lo]) * (k - lo)

def latency(rows, field):
    xs = [float(r[field]) for r in rows if r[field] != ""]
    if not xs:
        return {"n": 0}
    assert all(x >= 0 for x in xs)
    return {"n": len(xs), "mean": statistics.mean(xs), "median": percentile(xs, .5),
            "p95": percentile(xs, .95), "p99": percentile(xs, .99),
            "min": min(xs), "max": max(xs)}

def classification(rows):
    c = Counter()
    for r in rows:
        expected, actual = r["expected_decision"], r["decision"]
        assert expected in {"ATTACK", "BENIGN"}
        if actual not in {"ATTACK", "BENIGN"}:
            c["ERROR"] += 1
        elif expected == "ATTACK":
            c["TP" if actual == "ATTACK" else "FN"] += 1
        else:
            c["FP" if actual == "ATTACK" else "TN"] += 1
    tp, fn, fp, tn, err = (c[k] for k in ("TP","FN","FP","TN","ERROR"))
    n = tp+fn+fp+tn
    div = lambda a,b: a/b if b else None
    recall, specificity = div(tp,tp+fn), div(tn,tn+fp)
    return {"n":len(rows),"TP":tp,"FN":fn,"FP":fp,"TN":tn,"ERROR":err,
            "accuracy":div(tp+tn,n),"precision":div(tp,tp+fp),"recall":recall,
            "f1":div(2*tp,2*tp+fp+fn),"false_positive_rate":div(fp,fp+tn),
            "false_negative_rate":div(fn,fn+tp),"specificity":specificity,
            "balanced_accuracy":(recall+specificity)/2 if recall is not None and specificity is not None else None,
            "error_rate":div(err,len(rows)),
            "always_attack_baseline_accuracy":div(tp+fn,n)}

def main():
    with DATA.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len({r["record_no"] for r in rows}) == len(rows)
    assert all((r["stage3_status"] == "SKIP") == (r["rewrite_time"] == "") for r in rows)
    assert all(r["ambiguous_reference_label"] in ("Y","N") for r in rows)
    for r in rows:
        for i in (1,2,3):
            assert (r[f"stage{i}_status"] == "SKIP") == (r[f"stage{i}_time"] == "")
    categories = {}
    for cat in sorted({r["expected_category"] for r in rows if r["expected_category"]}):
        group = [r for r in rows if r["expected_decision"] == "ATTACK" and r["expected_category"] == cat]
        detected = sum(r["decision"] == "ATTACK" for r in group)
        exact = sum(r["decision"] == "ATTACK" and r["category_id"] == cat for r in group)
        categories[cat] = {"n":len(group),"detected":detected,"missed":sum(r["decision"]=="BENIGN" for r in group),"recall":detected/len(group),"exact_category":exact}
    reached = [r for r in rows if r["stage3_status"] in ("PASS","BLOCK")]
    skipped = [r for r in rows if r["stage3_status"] == "SKIP"]
    paths = {}
    for key, group in [("Stage 1 block",[r for r in rows if r["blocked_stage"]=="1"]),
                      ("Stage 2 block",[r for r in rows if r["blocked_stage"]=="2"]),
                      ("Stage 3 block",[r for r in rows if r["blocked_stage"]=="3"]),
                      ("BENIGN",[r for r in rows if r["decision"]=="BENIGN"])]:
        paths[key] = {"total_latency":latency(group,"total_time"),"classification":classification(group)}
    tps = [r for r in rows if r["expected_decision"]=="ATTACK" and r["decision"]=="ATTACK"]
    exact = sum(r["expected_category"]==r["category_id"] for r in tps)
    result = {"all":classification(rows),
              "unambiguous":classification([r for r in rows if r["ambiguous_reference_label"]=="N"]),
              "ambiguous":classification([r for r in rows if r["ambiguous_reference_label"]=="Y"]),
              "latency_s":{field:latency(rows,field) for field in TIME_FIELDS},
              "stage3_reached_total_latency_s":latency(reached,"total_time"),
              "stage3_skipped_total_latency_s":latency(skipped,"total_time"),
              "terminal_paths":paths, "expected_attack_categories":categories,
              "exact_category_matches_among_tp":exact,
              "predicted_decision_counts":dict(Counter(r["decision"] for r in rows)),
              "predicted_category_counts":dict(Counter(r["category_id"] for r in rows if r["category_id"])),
              "stage3_skipped_share": len(skipped)/len(rows)}
    print(json.dumps(result,indent=2,ensure_ascii=False))

if __name__ == "__main__":
    main()
