import json

def generate_stress(calls, events, count, pairs=10, invalid_every=0):
    if count<1 or pairs<1 or invalid_every<0: raise ValueError('Invalid workload')
    with open(calls,'w',encoding='utf8') as c, open(events,'w',encoding='utf8') as e:
        for i in range(count):
            cid=f'stress-{i}'
            turns=[]
            for j in range(pairs):
                turns.extend([dict(sequence=2*j,role='customer',text=f'Question {j} about case {i}.'),dict(sequence=2*j+1,role='agent',text=f'We can discuss repayment options for case {i}, item {j}.')])
            c.write(('invalid' if invalid_every and (i+1)%invalid_every==0 else json.dumps(dict(call_id=cid,turns=turns)))+'\n')
            e.write(json.dumps(dict(call_id=cid,events=[]))+'\n')
