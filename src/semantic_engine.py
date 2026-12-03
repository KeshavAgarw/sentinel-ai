"""Local multi-label text classifier. Scores are not calibrated probabilities."""
import json
import numpy as np
from scipy.special import expit
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.linear_model import LogisticRegression
from src.rule_engine import normalize

ROOT = Path(__file__).resolve().parents[1]
LABELS = ('P01','P02','P03','P05','P06','P07','P08','P09')

def load_rows(path):
    rows = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(rows,list) or not rows: raise ValueError('Empty dataset')
    seen=set()
    for row in rows:
        t=normalize(row['text']); labels=row['labels']
        if not t or t in seen or not isinstance(labels,list) or len(set(labels))!=len(labels) or not set(labels)<=set(LABELS):
            raise ValueError('Invalid or duplicate labelled row')
        seen.add(t)
    return rows

class SemanticEngine:
    def __init__(self, rows, threshold=0.5):
        if not 0 < threshold < 1: raise ValueError('Invalid threshold')
        self.threshold=threshold
        self.features=FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True)),('char',TfidfVectorizer(analyzer='char',ngram_range=(3,5),sublinear_tf=True))])
        x=self.features.fit_transform([normalize(r['text']) for r in rows])
        self.models={}
        for label in LABELS:
            y=[int(label in r['labels']) for r in rows]
            self.models[label]=LogisticRegression(C=5,class_weight='balanced',random_state=42,max_iter=1000).fit(x,y)
        self.weights=np.vstack([m.coef_[0] for m in self.models.values()])
        self.bias=np.array([m.intercept_[0] for m in self.models.values()])
    def scores(self,text):
        x=self.features.transform([normalize(text)])
        return dict(zip(self.models, map(float,expit(x @ self.weights.T + self.bias)[0])))
    def predict(self,text):
        return {k:v for k,v in self.scores(text).items() if v>=self.threshold}

def default_engine():
    return improved_engine()

class ImprovedEngine(SemanticEngine):
    def __init__(self, rows, validation):
        super().__init__(rows)
        self.thresholds = {}
        scores = [self.scores(r['text']) for r in validation]
        for label in LABELS:
            # Maximize F2 on validation only; ties favor higher thresholds.
            def objective(t):
                tp=fp=fn=0
                for r,s in zip(validation,scores):
                    actual=label in r['labels']; predicted=s[label]>=t
                    tp+=actual and predicted; fp+=not actual and predicted; fn+=actual and not predicted
                return (5*tp/(5*tp+4*fn+fp) if tp+fn+fp else 0,t)
            self.thresholds[label]=max((i/20 for i in range(5,16)),key=objective)
    def predict(self,text):
        return {k:v for k,v in self.scores(text).items() if v>=self.thresholds[k]}
    def predict_context(self,text,previous):
        from src.context import contextual_indicators
        result=self.predict(text)
        return result, contextual_indicators(text,previous)

def improved_engine():
    train=load_rows(ROOT/'datasets/semantic_train.json')+load_rows(ROOT/'datasets/semantic_expanded.json')
    validation=load_rows(ROOT/'datasets/semantic_validation.json')
    if len({normalize(r['text']) for r in train+validation}) != len(train+validation):
        raise ValueError('Training/validation overlap')
    return ImprovedEngine(train,validation)
