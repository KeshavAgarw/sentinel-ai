"""Held-out evaluation; thresholds fixed before inspecting evaluation scores."""
import json, platform
from sklearn.metrics import precision_recall_fscore_support, multilabel_confusion_matrix
from sklearn.preprocessing import MultiLabelBinarizer
from src.semantic_engine import ROOT,LABELS,load_rows,SemanticEngine
from src.rule_engine import normalize,indicators

def evaluate():
    train=load_rows(ROOT/'datasets/semantic_train.json'); test=load_rows(ROOT/'datasets/semantic_eval.json')
    if {normalize(r['text']) for r in train}&{normalize(r['text']) for r in test}: raise ValueError('Split overlap')
    engine=SemanticEngine(train); enc=MultiLabelBinarizer(classes=LABELS).fit([LABELS]); y=enc.transform([r['labels'] for r in test])
    baseline=[set(k for k,_ in indicators(r['text']))&set(LABELS) for r in test]
    ml=[set(engine.predict(r['text'])) for r in test]
    out={'python':platform.python_version(),'train_rows':len(train),'test_rows':len(test),'threshold':engine.threshold,'results':{}}
    for name,pred in [('lexical',baseline),('semantic',ml),('hybrid',[a|b for a,b in zip(baseline,ml)])]:
        p=enc.transform(pred); pr,re,f,_=precision_recall_fscore_support(y,p,average='micro',zero_division=0)
        out['results'][name]={'precision':pr,'recall':re,'f1':f,'confusion_by_policy':{k:m.tolist() for k,m in zip(LABELS,multilabel_confusion_matrix(y,p))},'safe_false_positive_rate':sum(bool(a) for a,r in zip(pred,test) if not r['labels'])/sum(not r['labels'] for r in test)}
    return out
if __name__=='__main__': print(json.dumps(evaluate(),indent=2))
