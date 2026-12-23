"""Reads the grammar of every headline: does it give an order, what is the object, does it tie a preposition to a pronoun?

Output: work/grammar.pkl, one row per headline.
"""
import re

import pandas as pd
import spacy

from clean import WORK

PRONOUN_OBJECTS = {'it', 'this', 'that', 'these', 'those', 'him', 'her', 'them', 'me', 'us', 'you', 'one', 'something', 'everything',
                   'anything', 'nothing', 'what', 'who', 'which', 'himself', 'herself', 'itself', 'themselves', 'yourself', 'myself'}
# Words that can come before the verb of an order: "So please watch...", "Now go and see..."
OPENERS = {'please', 'just', 'now', 'then', 'so', 'and', 'but', 'or', 'also', 'first', 'go', 'ahead', 'ok', 'okay', 'hey', 'yes', 'no',
           'maybe', 'seriously', 'here'}
# They look like orders and are not: "Bet you didn't know", "Thank goodness", "Oh wow"
NOT_ORDERS = {'bet', 'need', 'snap', 'preach', 'wonder', 'thank', 'hate', 'love', 'like', 'shoot', 'ugh', 'wow', 'oh', 'damn', 'screw',
              'want', 'wanna', 'excuse', 'say', 'honk', 'bless', 'happy'}
WH_TAGS = ('WRB', 'WP', 'WDT', 'WP$')


def sentence_case(h):
    """Headlines Come With A Capital On Every Word; the parser reads them better in sentence case."""
    h = re.sub('[‘’]', "'", h)
    h = re.sub('[“”]', '"', h)
    words = h.split(' ')
    if sum(w[:1].isupper() for w in words) / max(1, len(words)) <= .6:
        return h
    out, start = [], True
    for w in words:
        bare = re.sub(r'\W', '', w)
        keep = w if (len(bare) > 1 and w.isupper()) or re.fullmatch(r"\W*I('\w+)?\W*", w) else w.lower()
        if start and not re.match(r"\W*I'", keep):
            keep = re.sub(r'[a-z]', lambda m: m.group().upper(), keep, count=1)
        out.append(keep)
        start = bool(re.search(r"[.?!:][\"')]*$", w))
    return ' '.join(out)


def children(token, *deps):
    return [c for c in token.children if c.dep_ in deps]


def order(sent):
    """The verb that tells the reader to do something: base form, no subject, at the start of the sentence."""
    root = sent.root
    words = [t for t in sent if not t.is_punct and not t.is_space]
    if not words or root.pos_ not in ('VERB', 'AUX') or root.tag_ not in ('VB', 'VBP'):
        return None
    if root.lower_ in ('are', 'am', "'re", "'m", 'is') or root.lemma_.lower() in NOT_ORDERS:
        return None
    if re.search(r"\?[\"')\s]*$", sent.text) or words[0].lower_ == 'ever':
        return None  # "Want to know...?" asks, it does not order
    if children(root, 'nsubj', 'nsubjpass', 'csubj', 'expl'):
        return None
    if root.lemma_.lower() == 'wait' and not children(root, 'advcl', 'ccomp', 'xcomp', 'prep', 'dobj'):
        return None  # "Oh, wait..."
    if 'ask, don' in sent.text.lower():
        return None  # "Don't Ask, Don't Tell" is the name of a law
    if any(c.tag_ in ('TO', 'MD') or (c.dep_ == 'aux' and c.lower_ in ('did', 'does')) for c in root.children):
        return None
    before = [t for t in words if t.i < root.i]
    allowed = OPENERS | {'do', "n't", 'not', 'never'}
    if len(before) <= 3 and all(t.lower_ in allowed or (t.dep_ in ('advmod', 'intj', 'cc', 'npadvmod') and t.tag_ != 'WRB')
                                for t in before):
        return root
    if before and words[0].lower_ in ('if', 'when', 'before', 'after', 'for', 'in', 'to', 'while', 'next', 'once') \
            and any(t.text == ',' and root.i - 3 <= t.i < root.i for t in sent):
        return root  # "If you like cats, watch this"
    return None


def kind(token):
    return 'pronoun' if token.pos_ == 'PRON' or token.lower_ in PRONOUN_OBJECTS else 'noun'


def order_object(verb, nested=False):
    """What the order is about: a noun, a pronoun, a clause (see how..., find out what...) or nothing."""
    clause = children(verb, 'ccomp', 'xcomp')
    lemma = verb.lemma_.lower()
    if lemma == 'let' and clause and not nested:
        subject = children(clause[0], 'nsubj')
        if subject and subject[0].lower_ in ("'s", 'us'):
            return order_object(clause[0], True)  # "Let's talk about it"
    direct = children(verb, 'dobj', 'obj')
    if direct:
        return kind(direct[0])
    if lemma in ('look', 'listen', 'hear'):
        target = [o for p in children(verb, 'prep') if p.lower_ in ('at', 'to', 'from', 'about') for o in children(p, 'pobj')]
        if target:
            return kind(target[0])
    if clause:
        question_word = [t for t in clause[0].subtree if t.tag_ in WH_TAGS and verb.i < t.i <= verb.i + 3]
        subject = children(clause[0], 'nsubj', 'nsubjpass')
        if not question_word and subject and lemma in ('watch', 'see', 'hear', 'let', 'help', 'make', 'listen'):
            return kind(subject[0])  # "Watch a senator explain...": what you watch is the senator
        return 'clause'
    return 'nothing'


def read(doc):
    f = dict(action=0, object_of_order='', pronoun_object=0, quick_reference=0)
    for sent in doc.sents:
        verb = order(sent)
        if verb is not None and not f['action']:
            f['action'], f['object_of_order'] = 1, order_object(verb)
    for t in doc:
        if t.dep_ in ('dobj', 'obj') and t.head.pos_ in ('VERB', 'AUX') and kind(t) == 'pronoun':
            f['pronoun_object'] = 1  # "watch this", "what she did with it"
        if t.dep_ == 'pobj' and kind(t) == 'pronoun':
            f['quick_reference'] = 1  # "for you", "with it", "about them"
    return f


def table(headlines):
    nlp = spacy.load('en_core_web_lg', disable=['ner'])
    rows = []
    for h, doc in zip(headlines, nlp.pipe(map(sentence_case, headlines), batch_size=256)):
        rows.append(dict(headline=h, **read(doc), question=int('?' in h), number=int(bool(re.search(r'\d', h))), characters=len(h)))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    g = pd.read_pickle(WORK / 'headlines.pkl')
    t = table(g.headline.drop_duplicates().tolist())
    t.to_pickle(WORK / 'grammar.pkl')
    print(t[['action', 'quick_reference', 'pronoun_object', 'question', 'number', 'characters']].mean().round(3).to_string())
