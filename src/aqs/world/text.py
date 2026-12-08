"""Invented phrase bank for synthetic assessment evidence.

Each criterion has phrases that support it (``pos``) and phrases that count against it (``neg``). Phrases are
predicates that follow a subject ("Sam", "the child"). A share of phrases is held back from mapper training
(see ``split_phrases``) so the evidence mapper meets wording it has never seen, as it would on real reports.
No phrase here is taken from a published instrument.
"""

from __future__ import annotations

import numpy as np

PHRASES: dict[str, dict[str, list[str]]] = {
    "SC1": {
        "pos": [
            "rarely shares enjoyment or interests with other people",
            "struggles with back-and-forth conversation",
            "does not respond when other children try to engage",
            "keeps conversation on their own topic and seldom asks questions back",
            "shows little interest in sharing achievements with family",
            "does not bring toys over to show adults",
            "finds turn-taking in chat very hard",
        ],
        "neg": [
            "shares enjoyment and shows things to others",
            "takes turns well in conversation",
            "responds warmly when others start a conversation",
            "brings drawings over to share with adults",
        ],
    },
    "SC2": {
        "pos": [
            "makes limited eye contact",
            "rarely uses gestures such as pointing or waving",
            "has facial expressions that do not match what they say",
            "finds it hard to read other people's faces",
            "speaks in a flat tone with little expression",
            "seldom nods or shakes their head to answer",
        ],
        "neg": [
            "uses eye contact naturally",
            "points and gestures to communicate",
            "has varied facial expressions that fit the situation",
        ],
    },
    "SC3": {
        "pos": [
            "has no close friends and plays alone at break",
            "finds it hard to adjust behaviour to different social situations",
            "shows little interest in peers",
            "rarely joins imaginative play with others",
            "is left out of group games and does not seem to mind",
            "struggles to keep friendships going",
        ],
        "neg": [
            "has a stable group of friends",
            "joins in group play easily",
            "adapts behaviour well with different groups",
        ],
    },
    "RR1": {
        "pos": [
            "lines up toys in long rows",
            "repeats phrases from films over and over",
            "flaps hands when excited",
            "repeats the same body movements many times a day",
            "rocks back and forth when watching television",
            "echoes words that adults have just said",
        ],
        "neg": [
            "shows no repetitive movements",
            "plays in varied rather than repetitive ways",
            "does not repeat phrases from films",
        ],
    },
    "RR2": {
        "pos": [
            "becomes very distressed by small changes to routine",
            "insists on the same route to school every day",
            "needs to eat the same foods at every meal",
            "has meltdowns when plans change at short notice",
            "needs bedtime to follow exactly the same steps",
            "gets upset if furniture is moved",
        ],
        "neg": [
            "copes well with changes to plans",
            "is flexible when routines change",
            "manages a new route to school without distress",
        ],
    },
    "RR3": {
        "pos": [
            "has an intense interest in train timetables",
            "talks about one topic at great length",
            "has an unusually focused interest in dinosaurs",
            "collects and sorts bottle tops for hours",
            "memorises flag facts and wants to discuss nothing else",
        ],
        "neg": [
            "has a range of typical interests",
            "moves between hobbies like other children of that age",
        ],
    },
    "RR4": {
        "pos": [
            "covers ears at everyday noises",
            "is very sensitive to clothing labels",
            "seeks out spinning and deep pressure",
            "stares at lights for long periods",
            "refuses foods because of their texture",
            "becomes overwhelmed in busy supermarkets",
        ],
        "neg": [
            "has no sensory sensitivities",
            "tolerates noise and textures well",
        ],
    },
    "AD1": {
        "pos": [
            "is easily distracted and loses focus on tasks",
            "often loses belongings",
            "does not follow through on instructions",
            "makes careless mistakes in written work",
            "struggles to organise homework",
            "drifts off when spoken to directly",
            "starts tasks but rarely finishes them",
        ],
        "neg": [
            "sustains attention well on tasks",
            "follows instructions and completes work",
            "keeps track of belongings well",
        ],
    },
    "AD2": {
        "pos": [
            "cannot sit still and leaves their seat",
            "talks excessively and interrupts others",
            "is always on the go as if driven by a motor",
            "struggles to wait their turn",
            "blurts out answers before questions are finished",
            "climbs on furniture when it is not appropriate",
        ],
        "neg": [
            "sits calmly through lessons",
            "waits their turn appropriately",
            "plays quietly when asked",
        ],
    },
    "AD3": {
        "pos": [
            "has had these difficulties since before age five",
            "has been restless since nursery",
            "showed the same difficulties in early years reports",
            "was described as unusually active as a toddler",
        ],
        "neg": [
            "only began having difficulties in the last year",
            "had no concerns raised before secondary school",
        ],
    },
    "AD4": {
        "pos": [
            "shows the same difficulties at home and at school",
            "behaves the same way with grandparents and at after-school club",
            "has the same problems in every setting",
            "struggles in the same ways at home, at school and at clubs",
        ],
        "neg": [
            "is only a concern at home and not at school",
            "presents difficulties in one setting only",
        ],
    },
    "AD5": {
        "pos": [
            "is falling behind in reading and maths because of these difficulties",
            "has been removed from class several times this term",
            "loses friendships because of impulsive behaviour",
            "needs constant adult support to complete schoolwork",
            "has been injured several times through impulsive play",
        ],
        "neg": [
            "is doing well academically and socially",
            "copes well with schoolwork without extra support",
        ],
    },
}

DISTRACTORS = [
    "enjoys swimming at weekends",
    "sleeps well most nights",
    "has a younger sister",
    "likes drawing animals",
    "eats a varied diet",
    "was born at full term",
    "has up to date vaccinations",
    "lives with both parents",
    "enjoys trips to the park",
    "wears glasses for reading",
    "has a pet cat at home",
    "travels to school by bus",
]

PREFIXES: dict[str, list[tuple[str, str]]] = {
    # (template, setting). {c} is the child.
    "parent_history": [("Mum reports that {c}", "home"), ("Dad describes how {c}", "home"), ("Parents say {c}", "home")],
    "school_report": [("The teacher notes that {c}", "school"), ("In class, {c}", "school"), ("The SENCo reports that {c}", "school")],
    "observation": [("During the observation, {c}", "clinic"), ("In clinic, {c}", "clinic")],
    "questionnaire": [("The parent questionnaire indicates {c}", "home"), ("The teacher questionnaire indicates {c}", "school")],
}
NEGATORS = ["No one has seen that {c}", "There is no report that {c}"]
CHILD = ["the child", "Sam", "Alex", "Jo", "Riley", "Kai", "Noor", "Ava", "Leo", "Maya"]
FILLERS = ["", "", "", "quite often", "at times", "according to recent notes", "this year"]


def split_phrases(rng: np.random.Generator, unseen_share: float) -> tuple[dict, dict]:
    """Split each phrase list into a training part and a part only real cases use."""
    train: dict[str, dict[str, list[str]]] = {}
    unseen: dict[str, dict[str, list[str]]] = {}
    for cid, sides in PHRASES.items():
        train[cid], unseen[cid] = {}, {}
        for side, items in sides.items():
            order = list(rng.permutation(len(items)))
            k = max(1, int(round(len(items) * unseen_share))) if len(items) > 2 else 0
            unseen[cid][side] = [items[i] for i in order[:k]]
            train[cid][side] = [items[i] for i in order[k:]]
    return train, unseen


def render(rng: np.random.Generator, source: str, phrase: str, negated: bool) -> tuple[str, str]:
    """One sentence and its true setting."""
    child = CHILD[rng.integers(len(CHILD))]
    if negated:
        template, setting = NEGATORS[rng.integers(len(NEGATORS))], PREFIXES[source][rng.integers(len(PREFIXES[source]))][1]
    else:
        template, setting = PREFIXES[source][rng.integers(len(PREFIXES[source]))]
    filler = FILLERS[rng.integers(len(FILLERS))]
    text = f"{template.format(c=child)} {phrase}{(' ' + filler) if filler else ''}."
    if rng.random() < 0.08:  # a typo, as in dictated notes
        i = int(rng.integers(1, max(2, len(text) - 2)))
        text = text[:i] + text[i + 1 :]
    return text[0].upper() + text[1:], setting
