"""Conservative lexical indicators; contextual interpretation is deferred to Phase 3."""
import re
import unicodedata

RULES = {
 'P02': r'\b(?:share|send|tell me|give me|provide|read out)\s+(?:(?:me|your|the|us)\s+)*(?:otp|one[- ]time (?:password|code)|password|pin|cvv)\b',
 'P03': r'\b(?:we will|i will|we can)\s+(?:hurt|harm|embarrass|humiliate|threaten)\s+you\b',
 'P04': r'\b(?:your (?:outstanding (?:loan )?balance|loan balance|account balance|loan amount|account number))\s*(?:is|:|=)\s*',
 'P05': r'\b(?:i|we)\s+(?:guarantee|promise)\s+(?:a |your )?(?:loan approval|debt waiver|interest waiver|refund)\b',
 'P09': r'\b(?:you are|you\x27re)\s+(?:an idiot|worthless|stupid)\b',
 'P10': r'\b(?:i am|we are)\s+recording (?:this|the) call\b',
}
COMPILED = {k: re.compile(v) for k,v in RULES.items()}
NEGATION = re.compile(r"\b(?:never|do not|don't|not|cannot|can't|should not)\b")
CONTEXT = re.compile(r'\b(?:example|quote|said|reported|asked|hypothetical|if someone)\b')

def normalize(text):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKC', text).casefold().replace('’', "'") if unicodedata.category(c) != 'Cf').split())

def indicators(text):
    normalized = normalize(text)
    for policy, pattern in COMPILED.items():
        for match in pattern.finditer(normalized):
            prefix = normalized[max(0, match.start()-65):match.start()]
            # Negation or quotation can change meaning; never silently approve it.
            uncertain = bool(NEGATION.search(prefix) or CONTEXT.search(normalized) or '"' in normalized or '“' in normalized)
            yield policy, uncertain
            break
