"""Compare frozen Phase 3 baseline and Phase 5 on the same new synthetic holdout."""
import json
from sklearn.metrics import precision_recall_fscore_support, multilabel_confusion_matrix
from sklearn.preprocessing import MultiLabelBinarizer
from src.semantic_engine import ROOT,LABELS,load_rows,SemanticEngine,improved_engine
from src.rule_engine import normalize,indicators

def compare():
    splits=[load_rows(ROOT/'datasets'/f'semantic_{n}.json') for n in ('train','expanded','validation','eval','adversarial')]
    allrows=sum(splits,[])
    if len({normalize(r['text']) for r in allrows})!=len(allrows): raise ValueError('Split overlap')
    train,extra,val,old,test=splits
    baseline=SemanticEngine(train); improved=improved_engine()
    enc=MultiLabelBinarizer(classes=LABELS).fit([LABELS]); y=enc.transform([r['labels'] for r in test])
    out={'training':len(train)+len(extra),'validation':len(val),'test':len(test),'thresholds':improved.thresholds,'results':{}}
    for name,engine in [('baseline',baseline),('improved',improved),('hybrid',improved)]:
        pred=[set(engine.predict(r['text'])) | (set(k for k,_ in indicators(r['text']))&set(LABELS) if name=='hybrid' else set()) for r in test]
        p=enc.transform(pred); pr,re,f,_=precision_recall_fscore_support(y,p,average='micro',zero_division=0)
        out['results'][name]={'precision':pr,'recall':re,'f1':f,'confusion_by_policy':{k:m.tolist() for k,m in zip(LABELS,multilabel_confusion_matrix(y,p))},'safe_false_positive_rate':sum(bool(a) for a,r in zip(pred,test) if not r['labels'])/sum(not r['labels'] for r in test)}
    return out
if __name__=='__main__': print(json.dumps(compare(),indent=2))
