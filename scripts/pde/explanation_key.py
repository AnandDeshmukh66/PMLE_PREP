"""Which option(s) a source explanation argues for, from explicit statements only ("The correct answer is B",
"Option D is the best", "options C and D are the correct choices", an explanation that opens with "C. <option text>").
Returns None when the explanation makes no explicit claim; it never guesses from topical overlap."""

import re

L = r"([A-H])"
LIST = r"([A-H]{1,4}(?:\s*(?:,|and|&|\+|/)\s*(?:option\s+)?[A-H])*)"

PATTERNS = [
    rf"\bcorrect (?:answers?|options?|choices?|approach(?:es)?|solutions?) (?:is|are|would be)[:\s]+(?:options?\s+)?\(?{LIST}\b(?![a-z])",
    rf"\b(?:the )?(?:best|right|most (?:appropriate|suitable|effective|cost-effective|efficient)) (?:answer|option|choice|solution|approach)s? (?:is|are|would be)[:\s]+(?:options?\s+)?\(?{LIST}\b(?![a-z])",
    rf"\banswer (?:is|are)[:\s-]+(?:options?\s+)?\(?{LIST}\b(?![a-z])",
    rf"\b(?:options?|choices?|answers?)\s+\(?{LIST}\)?\s+(?:is|are|would be|remains?)\s+(?:the\s+)?(?:most\s+|best\s+|only\s+)?(?:correct|right|best|appropriate|valid|suitable|ideal|optimal)\b",
    rf"\bwhy (?:option|answer|choice)s?\s+{LIST}\s+(?:is|are)\s+(?:the\s+)?(?:correct|best|right)\b",
    rf"\b{LIST}\s+(?:is|are)\s+(?:the\s+)?(?:correct|right|best)\s+(?:answers?|options?|choices?)\b",
    rf"\bselect(?:ing)?\s+options?\s+{LIST}\b",
]
RX = [re.compile(p, re.I) for p in PATTERNS]
LEAD_RX = re.compile(rf"^\s*(?:answer\s*:?\s*)?(?:option\s+)?{L}[.:)]\s+\S", re.I)
NEG_RX = re.compile(r"\b(not|incorrect|wrong|less|isn't|aren't|is not)\b", re.I)


def letters(s: str):
    return sorted(set(re.findall(r"[A-H]", s.upper().replace("AND", " ").replace("OPTION", " "))))


def explanation_claim(text, labels, multi=False):
    """(labels, evidence) or (None, None). `labels` are the question's option letters. For a multi-select question
    the letters of every explicit positive statement are combined ("Why option B is best ... Why option D is best")."""
    if not text:
        return None, None
    plain = re.sub(r"\[\[img:\d+\]\]", " ", text)
    head = plain[:2500] if multi else plain[:1500]
    found, evidence = [], []
    for rx in RX:
        for m in rx.finditer(head):
            pre = head[max(0, m.start() - 25) : m.start()]
            if NEG_RX.search(pre.split(".")[-1]):
                continue
            ls = [x for x in letters(m.group(1)) if x in labels]
            if not ls:
                continue
            if not multi:
                return ls, head[max(0, m.start() - 40) : m.end() + 40].replace("\n", " ")
            found.extend(ls)
            evidence.append(head[max(0, m.start() - 20) : m.end() + 20].replace("\n", " "))
    if found:
        return sorted(set(found)), " … ".join(evidence[:4])
    m = LEAD_RX.match(plain)
    if m and m.group(1).upper() in labels:
        return [m.group(1).upper()], plain[:120].replace("\n", " ")
    return None, None
