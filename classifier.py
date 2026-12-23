"""Trained incident classifier for citizen reports: TF-IDF features + logistic regression.

The model is trained in memory from classifier_data.training_set() the first time it is
needed (about a second), so no model file is stored or loaded.
predict() returns the incident type, its service, a confidence, the words that most
supported the decision, and whether the report should go to human review.
"""
from functools import lru_cache
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from classifier_data import training_set, SERVICE_OF

# Below this probability the report is not routed automatically.
THRESHOLD = 0.45

def build():
    # Word features are readable (used for explanations); character features handle typos
    # such as "electricty" or "transfomer". No stop-word list: words like "no", "out" and
    # "off" carry meaning here.
    features = FeatureUnion([
        ('word', TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
        ('char', TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True, min_df=2)),
    ])
    # Regularization strength C=10 (alpha=0.1). scikit-learn 1.10 renamed C to alpha.
    strength = dict(alpha=0.1) if 'alpha' in LogisticRegression().get_params() else dict(C=10)
    return Pipeline([('features', features), ('model', LogisticRegression(max_iter=3000, **strength))])

@lru_cache(maxsize=1)
def model():
    texts, labels = training_set()
    return build().fit(texts, labels)

def evidence(text, kind, n=4):
    """Words in the report that pushed the model most toward `kind`."""
    clf = model(); features = clf.named_steps['features']; lr = clf.named_steps['model']
    x = features.transform([text]).tocsr(); names = features.get_feature_names_out()
    weights = lr.coef_[list(lr.classes_).index(kind)]
    scored = [(x.data[i] * weights[j], names[j][len('word__'):]) for i, j in enumerate(x.indices) if names[j].startswith('word__')]
    return [term for score, term in sorted(scored, reverse=True)[:n] if score > 0]

def predict(text, category='Not sure'):
    """Classify a report. `category` is the service the citizen picked ('Not sure' if none).

    A chosen service limits the answer to that service's incident types. The report is
    flagged for review if confidence is below THRESHOLD, or if the model is confident the
    report belongs to a different service than the one the citizen picked.
    """
    clf = model(); probs = clf.predict_proba([text])[0]; classes = [str(c) for c in clf.classes_]
    order = sorted(range(len(classes)), key=lambda i: -probs[i])
    allowed = [i for i in order if SERVICE_OF[classes[i]] == category] or order
    best = allowed[0]; kind = classes[best]; confidence = float(probs[best])
    conflict = bool(order[0] != best and probs[order[0]] >= THRESHOLD)
    return dict(kind=kind, service=SERVICE_OF[kind], confidence=round(confidence, 3),
                review=bool(confidence < THRESHOLD or conflict), conflict=conflict,
                alternatives=[dict(kind=classes[i], confidence=round(float(probs[i]), 3)) for i in order[:3]],
                evidence=evidence(text, kind), model='TF-IDF + logistic regression')


if __name__ == '__main__':
    import json
    samples = [
        ('Sparking power line across Baxter Rd', 'Not sure'),
        ('Large pothole on Oak Street near school', 'Not sure'),
        ('The traffic light is completely dark', 'Not sure'),
        ('No water coming from any tap', 'Not sure'),
        ('Huge pothole in the road, my tire popped', 'Water services'),
    ]
    for text, cat in samples:
        print(f'{text!r} [{cat}]\n  -> {json.dumps(predict(text, cat))}')
