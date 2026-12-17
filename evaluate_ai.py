"""Compare the original keyword rules with the trained classifier on the held-out test set.

Run:  python evaluate_ai.py
Writes classifier_results.json and prints a summary table.

A report sent to review counts as "not routed". Accuracy counts it as wrong; routed
precision measures how often an automatic routing decision was correct.
"""
import json
from collections import Counter
from sklearn.metrics import f1_score, confusion_matrix
from classifier_data import TEST, SERVICE_OF, PHRASES, training_set
from classifier import predict, THRESHOLD
from mobile_api import classify_rules, RULES

REVIEW = 'Review required'

def score(gold, pred):
    routed = [(g, p) for g, p in zip(gold, pred) if p != REVIEW]
    gold_s = [SERVICE_OF[g] for g in gold]; pred_s = [SERVICE_OF.get(p, REVIEW) for p in pred]
    return dict(cases=len(gold),
                kind_accuracy=round(sum(g == p for g, p in zip(gold, pred)) / len(gold), 3),
                kind_macro_f1=round(f1_score(gold, pred, labels=sorted(set(gold)), average='macro', zero_division=0), 3),
                service_accuracy=round(sum(g == p for g, p in zip(gold_s, pred_s)) / len(gold), 3),
                routed_share=round(len(routed) / len(gold), 3),
                routed_precision=round(sum(g == p for g, p in routed) / len(routed), 3) if routed else None)

def run():
    texts = [t for t, _ in TEST]; gold = [k for _, k in TEST]
    rules = [classify_rules(t, 'Not sure')[1] or REVIEW for t in texts]
    ml = [predict(t) for t in texts]
    ml_routed = [p['kind'] if not p['review'] else REVIEW for p in ml]
    ml_top = [p['kind'] for p in ml]                      # model's top answer, no review threshold
    covered = {k for _, k, _ in RULES}                    # incident types the keyword rules can name
    subset = [i for i, g in enumerate(gold) if g in covered]
    pick = lambda xs: [xs[i] for i in subset]
    labels = sorted(PHRASES)
    result = dict(
        note='Synthetic, hand-written prototype data. Not real citizen reports; does not establish real-world accuracy.',
        training_examples=len(training_set()[0]), test_examples=len(TEST), review_threshold=THRESHOLD,
        incident_types=len(labels), rule_covered_types=len(covered),
        all_test_cases=dict(keyword_rules=score(gold, rules), trained_model=score(gold, ml_routed), trained_model_no_threshold=score(gold, ml_top)),
        rule_covered_types_only=dict(keyword_rules=score(pick(gold), pick(rules)), trained_model=score(pick(gold), pick(ml_routed))),
        per_type_f1={k: round(v, 3) for k, v in zip(labels, f1_score(gold, ml_top, labels=labels, average=None, zero_division=0))},
        confusion_labels=labels, confusion_matrix=confusion_matrix(gold, ml_top, labels=labels).tolist(),
        model_errors=[dict(text=t, expected=g, predicted=p['kind'], confidence=p['confidence']) for t, g, p in zip(texts, gold, ml) if p['kind'] != g],
        rules_unrouted=Counter(g for g, r in zip(gold, rules) if r == REVIEW))
    return result

def table(r):
    rows = [('Keyword rules', r['all_test_cases']['keyword_rules']), ('Trained model', r['all_test_cases']['trained_model']),
            ('Trained model, no review threshold', r['all_test_cases']['trained_model_no_threshold']),
            ('Keyword rules (rule-covered types)', r['rule_covered_types_only']['keyword_rules']),
            ('Trained model (rule-covered types)', r['rule_covered_types_only']['trained_model'])]
    cols = ['cases', 'kind_accuracy', 'kind_macro_f1', 'service_accuracy', 'routed_share', 'routed_precision']
    out = ['%-38s' % 'Method' + ''.join('%17s' % c for c in cols)]
    for name, s in rows: out.append('%-38s' % name + ''.join('%17s' % s[c] for c in cols))
    return '\n'.join(out)

if __name__ == '__main__':
    r = run()
    with open('classifier_results.json', 'w', encoding='utf-8') as f: json.dump(r, f, indent=2)
    print(r['note']); print(f"Training examples: {r['training_examples']}  Test examples: {r['test_examples']}  Review threshold: {r['review_threshold']}")
    print(table(r))
    print(f"\nModel errors (top answer wrong): {len(r['model_errors'])}")
    for e in r['model_errors']: print(f"  {e['expected']:>20} -> {e['predicted']:<20} {e['confidence']:.2f}  {e['text']}")
