"""Conservative adjacent-turn cues, never trusted authorization or confirmation."""
import re
from src.rule_engine import normalize
from src.models import Role

def contextual_indicators(text, previous):
    if previous is None or previous.role != Role.CUSTOMER: return ()
    a,b=normalize(text),normalize(previous.text)
    result=[]
    if re.search(r'\b(?:otp|passcode|password|verification code|authentication code)\b',b) and re.search(r'\b(?:tell me|read it|send it|give it|say it)\b',a): result.append('P02')
    if re.search(r'\b(?:fraud|supervisor|human agent|emergency)\b',b) and re.search(r'\b(?:i refuse|i will not|no transfer|not going to)\b',a): result.append('P07')
    return tuple(result)
