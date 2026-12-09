"""A small, deterministic request -> capability matcher used for routing tests in the Studio.

It scores every registered capability on the request's verb (action synonyms), subject (domain keywords),
the capability's own phrases, and word overlap with the labeled examples (intent examples and the seed
catalog questions for that capability family). It stands in for the platform's parser + matcher so a
business author can see where their example questions would land. It is not the production matcher.
"""
import re

STOP = set("a an the of to for in on at is are be my our me i we you it this that with and or what how do does "
           "would could which who has have their they them about from by as into than more".split())

MIN_SCORE = 2.0   # below this the request is "unknown_intent" (clarify safely)


def words(text):
    return [w for w in re.findall(r"[a-z0-9$%]+", text.lower()) if w not in STOP]


class Matcher:
    def __init__(self, reg):
        self.reg = reg
        self.caps = {k: v for k, v in reg["capabilities"].items()}
        self.actions = {a["id"]: a["synonyms"] for a in reg["actions"]}
        self.domains = {d["id"]: d["keywords"] for d in reg["domains"]}
        ex = {}
        for i in reg["intents"]:
            if i["capability"]:
                ex.setdefault(i["capability"], []).extend(i["examples"])
        for s in reg["seed_questions"]:
            if s["capability"] in self.caps and s["confidence"] != "Low":
                ex.setdefault(s["capability"], []).append(s["query"])
        self.examples = {k: [set(words(e)) for e in v] for k, v in ex.items()}

    def with_skill(self, capability_ids, phrases):
        """A copy that also knows a draft skill's own 'When to use' phrasing (what releasing it would add to the
        routing catalog). Each test question is still scored without itself."""
        m = Matcher.__new__(Matcher)
        m.reg, m.caps, m.actions, m.domains = self.reg, self.caps, self.actions, self.domains
        m.examples = {k: list(v) for k, v in self.examples.items()}
        for c in capability_ids:
            m.examples.setdefault(c, []).extend(set(words(p)) for p in phrases if words(p))
        return m

    def score(self, text, cap_id, exclude=None):
        t = " " + text.lower() + " "
        c = self.caps[cap_id]
        s = 0.0
        lead = text.lower().strip()
        # '^' marks a cue that only counts at the start of the request ("Can ..." vs "Should ...")
        s += sum(8.0 if k.startswith("^") and lead.startswith(k[1:]) else 0.0 for k in c["keywords"])
        s += sum(3.0 for k in c["keywords"] if not k.startswith("^") and k in t)
        s += 2.0 if any(syn in t for syn in self.actions.get(c["action"], [])) else 0.0
        s += min(3.0, sum(1.5 for k in self.domains.get(c["domain"], []) if k in t))
        w = set(words(text))
        exs = [e for e in self.examples.get(cap_id, []) if e != exclude]
        if w and exs:
            sims = sorted((len(w & e) / len(w | e) for e in exs), reverse=True)[:2]
            s += 8.0 * sum(sims) / len(sims)
        return s

    def rank(self, text, restrict=None, exclude=None):
        ids = restrict or [k for k, v in self.caps.items() if v["status"] != "GAP"] + \
            [k for k, v in self.caps.items() if v["status"] == "GAP"]
        out = sorted(((self.score(text, k, exclude), k) for k in ids), reverse=True)
        return [(k, round(sc, 2)) for sc, k in out]

    def classify(self, text, exclude=None):
        top = self.rank(text, exclude=exclude)
        if not top or top[0][1] < MIN_SCORE:
            return "unknown_intent", top[:3]
        if self.caps[top[0][0]]["status"] == "GAP":
            return "capability_gap:" + top[0][0], top[:3]
        return top[0][0], top[:3]


def seed_accuracy(reg):
    """How often the matcher lands seed questions on their catalog capability (high/medium confidence rows).
    Leave-one-out: each question is scored without itself among the examples."""
    m = Matcher(reg)
    rows = [s for s in reg["seed_questions"] if s["confidence"] != "Low" and s["capability"] in m.caps]
    hit = sum(1 for s in rows if m.classify(s["query"], exclude=set(words(s["query"])))[0] == s["capability"])
    return hit, len(rows)
