#!/usr/bin/env python3
"""Build the demo and edge-case document sets in data/.

    python3 data/make_demo.py

Writes
  data/demo/          30 documents: originals, exact copies, light / medium /
                      heavy edits, partial copies, paraphrases, unrelated texts
  data/demo_queries/  documents to use with --query (not part of the collection)
  data/edge/          inputs that test input handling (empty, binary, CRLF, ...)
  data/demo/EXPECTED.md   every intended relationship with its true Jaccard
                          similarity (2-word shingles), so a demo can be
                          checked against the right answer

Edits are deterministic (fixed seed), so running it again gives the same files.
"""
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEED = 2026

# ---------------------------------------------------------------- base texts

BASES = {
    "climate_agriculture": (
        "Climate change is already changing the way farmers in India plan their year. "
        "The monsoon arrives later than it used to and often ends with a few very heavy "
        "storms instead of steady rain across the season. Many small farmers depend on "
        "rain alone, so a delay of two weeks can ruin the timing of sowing. Rising "
        "temperatures also reduce the yield of wheat, because the grain fills poorly when "
        "the nights stay warm in March. Farmers have started to respond in simple ways. "
        "Some choose crops that need less water, such as millets, and others use drip "
        "irrigation to save groundwater. Weather information sent by text message helps "
        "them decide when to sow and when to spray. These changes are useful, but they "
        "need support from the government in the form of credit, insurance and better "
        "storage, so that one bad season does not push a family into debt."
    ),
    "hash_tables": (
        "A hash table stores data as key and value pairs and finds any key in constant "
        "time on average. It keeps an array of slots and uses a hash function to turn "
        "each key into a slot number. When two keys land in the same slot we have a "
        "collision, and there are two common ways to handle it. Separate chaining keeps a "
        "linked list in every slot, so colliding keys simply join the list. Open "
        "addressing keeps every key inside the array and, on a collision, probes the next "
        "slots until it finds an empty one. Linear probing checks the very next slot, "
        "which is simple and friendly to the cache. The load factor is the number of keys "
        "divided by the number of slots. When it grows too high, lookups slow down, so the "
        "table is resized to a larger array and every key is inserted again."
    ),
    "tech_fest": (
        "The annual technical festival at the college ended on Sunday after three busy "
        "days of events. More than two thousand students from nearby colleges took part "
        "in coding contests, robotics battles and a hackathon that ran through the night. "
        "The winning hackathon team built an app that helps farmers report crop disease "
        "with a photo taken on a basic phone. A panel of teachers and engineers judged "
        "the projects on how useful they were and how well they worked in a live demo. "
        "The robotics arena drew the biggest crowd, with machines pushing each other off "
        "a raised platform. Organisers said the festival was the largest so far and thanked "
        "the volunteers who managed registration, food and the sound system. Next year "
        "they plan to add a track for hardware projects and a workshop for first year students."
    ),
    "laptop_review": (
        "This laptop is a good choice for students who want a light machine for notes, "
        "coding and video calls. It weighs a little over one kilogram and the battery "
        "lasted about nine hours in our test of web browsing and document editing. The "
        "keyboard is comfortable for long typing sessions, although the keys are slightly "
        "shallow. The screen is bright enough for indoor use but looks dull in direct "
        "sunlight. Performance is smooth for everyday tasks, and it compiled a medium sized "
        "project in under a minute. The fan stays quiet most of the time and only becomes "
        "loud during long builds or games. There are two USB ports, a headphone jack and a "
        "card reader, which is more than most thin laptops offer. The main weakness is the "
        "webcam, which gives grainy pictures in a dim room. Overall it offers fair value for its price."
    ),
    "masala_dosa": (
        "To make masala dosa, soak rice and urad dal separately for about six hours. Grind "
        "them into a smooth batter, mix with salt and leave it to ferment overnight in a "
        "warm place. The batter should rise and smell slightly sour in the morning. For "
        "the filling, boil potatoes, peel them and break them into rough pieces. Heat oil "
        "in a pan, add mustard seeds, curry leaves, green chillies and sliced onions, and "
        "cook until the onions are soft. Add turmeric and the potatoes, then mix gently so "
        "the pieces stay whole. Heat a flat pan, pour a ladle of batter in the centre and "
        "spread it thin in circles. Drizzle oil around the edges and cook until the bottom "
        "turns golden and crisp. Place a spoon of filling in the middle, fold the dosa and "
        "serve it hot with coconut chutney and sambar."
    ),
    "binary_search": (
        "Binary search finds a value in a sorted array by repeatedly halving the part of "
        "the array that could still contain it. It starts by comparing the target with the "
        "middle element. If they are equal the search is over. If the target is smaller, "
        "the search continues in the left half, and if it is larger, in the right half. "
        "Each step removes half of the remaining elements, so an array of one million "
        "values needs at most twenty comparisons. This is why binary search runs in "
        "logarithmic time, while a linear scan needs time proportional to the length of "
        "the array. The method only works when the data is sorted, and keeping data sorted "
        "has its own cost when there are many insertions. A common bug is computing the "
        "middle index as the sum of the two ends divided by two, which can overflow for "
        "very large arrays in languages with fixed size integers."
    ),
}

# Hand-written rewordings: same meaning, different words. MinHash measures
# shared word sequences, so these score low on purpose (a known limit to show).
PARAPHRASES = {
    "climate_agriculture": (
        "Indian farmers are being forced to rethink their calendar because the climate is "
        "shifting. Rains now come late and finish with sudden downpours rather than a "
        "steady season. For growers who rely only on rainfall, waiting an extra fortnight "
        "can wreck the sowing schedule. Hotter March nights also cut wheat harvests since "
        "the grain does not fill properly. In reply, many have switched to hardy millets or "
        "adopted drip systems to protect wells, and they use SMS forecasts to time their "
        "work. Such steps help, yet without loans, crop cover and proper warehouses from "
        "the state, a single failed harvest can still leave a household in debt."
    ),
    "hash_tables": (
        "Hash maps keep pairs of keys and values and usually locate an entry in O(1). A "
        "hashing function converts a key into an index into an underlying array. If two "
        "keys map to one index, a clash occurs. Chaining resolves it by hanging a list off "
        "each index; probing instead searches onward through the array for a free "
        "position, and checking neighbouring cells one by one suits the CPU cache well. "
        "Once entries outnumber cells by too much, performance drops, so the structure "
        "grows into a bigger array and re-inserts everything."
    ),
}

UNRELATED = {
    "photosynthesis": (
        "Photosynthesis is the process green plants use to turn light into chemical energy. "
        "Inside the chloroplasts, chlorophyll absorbs sunlight, and the plant combines "
        "carbon dioxide from the air with water from the soil to make glucose. Oxygen is "
        "released as a by-product, which is why forests matter so much for the air we breathe."
    ),
    "cricket_match": (
        "Chasing two hundred and eighty runs on a slow pitch, the home side lost early "
        "wickets but recovered through a calm partnership in the middle overs. The captain "
        "scored a patient century, and the last ten overs brought quick boundaries that "
        "sealed the win with an over to spare."
    ),
    "library_notice": (
        "The central library will remain closed on the second Saturday of every month for "
        "stock verification. Books due on that day can be returned on the following Monday "
        "without a fine. Students may use the reading room in the east block during the closure."
    ),
    "travel_hampi": (
        "Hampi is best explored early in the morning before the rocks heat up. Rent a "
        "bicycle near the bazaar, visit the stone chariot and the Vittala temple first, and "
        "climb Matanga hill for the sunset view over the boulders and banana fields."
    ),
    "git_basics": (
        "Git records the history of a project as a series of commits. Each commit stores a "
        "snapshot of the tracked files and a pointer to its parent. Branches are just "
        "movable names for commits, which makes creating and switching them cheap."
    ),
    "sleep_health": (
        "Most adults need seven to nine hours of sleep. Going to bed at the same time each "
        "night, keeping screens out of the bedroom and avoiding caffeine late in the day "
        "all make it easier to fall asleep and wake up rested."
    ),
}

# Word substitutions used for edits (both directions are used).
SYNONYMS = {
    "already": "now", "changing": "altering", "farmers": "growers", "plan": "organise",
    "arrives": "comes", "later": "afterwards", "often": "frequently", "heavy": "intense",
    "storms": "showers", "steady": "regular", "small": "minor", "depend": "rely",
    "delay": "lag", "ruin": "spoil", "rising": "increasing", "reduce": "lower",
    "started": "begun", "simple": "basic", "choose": "pick", "need": "require",
    "save": "conserve", "helps": "assists", "decide": "choose", "useful": "helpful",
    "support": "backing", "better": "improved", "stores": "keeps", "finds": "locates",
    "average": "typical", "uses": "applies", "turn": "convert", "common": "usual",
    "handle": "manage", "simply": "just", "inside": "within", "empty": "free",
    "checks": "tests", "number": "count", "grows": "rises", "high": "large",
    "slow": "drag", "larger": "bigger", "annual": "yearly", "ended": "finished",
    "busy": "packed", "students": "learners", "nearby": "local", "contests": "competitions",
    "built": "made", "basic": "simple", "judged": "rated",
    "biggest": "largest", "crowd": "audience", "machines": "robots",
    "thanked": "praised", "managed": "handled", "add": "include",
    "good": "fine", "light": "portable", "lasted": "ran", "comfortable": "pleasant",
    "slightly": "a bit", "bright": "clear", "dull": "faded", "smooth": "fluid",
    "everyday": "daily", "quiet": "silent", "loud": "noisy", "weakness": "flaw",
    "grainy": "noisy", "dim": "dark", "fair": "decent", "soak": "steep",
    "leave": "keep", "warm": "heated", "rise": "swell",
    "rough": "uneven", "soft": "tender", "gently": "softly", "whole": "intact",
    "flat": "wide", "thin": "fine", "golden": "brown", "crisp": "crunchy", "hot": "warm",
    "repeatedly": "again and again", "compares": "checks",
    "smaller": "lower", "removes": "drops", "remaining": "left",
    "large": "huge", "fixed": "set",
}

SENTENCE = re.compile(r"(?<=[.!?])\s+")


def sentences(text):
    return SENTENCE.split(text.strip())


def substitute(text, rate, rng):
    """Replace about `rate` of the words that have a synonym."""
    words = text.split(" ")
    spots = [i for i, w in enumerate(words) if re.sub(r"\W", "", w).lower() in SYNONYMS]
    for i in rng.sample(spots, round(len(spots) * rate)):
        core = re.sub(r"\W", "", words[i])
        repl = SYNONYMS[core.lower()]
        if core[0].isupper():
            repl = repl[0].upper() + repl[1:]
        words[i] = words[i].replace(core, repl)
    return " ".join(words)


def drop_sentences(text, count, rng):
    s = sentences(text)
    for _ in range(count):
        s.pop(rng.randrange(1, len(s)))
    return " ".join(s)


def half(text, first):
    s = sentences(text)
    mid = len(s) // 2
    return " ".join(s[:mid] if first else s[mid:])


# ---------------------------------------------------------------- similarity (same rules as the engine)

def shingles(text, k=2):
    words = re.sub(r"[^a-z0-9]", " ", text.lower()).split()
    if not words:
        return set()
    if len(words) < k:
        return {" ".join(words)}
    return {" ".join(words[i:i + k]) for i in range(len(words) - k + 1)}


def jaccard(a, b):
    sa, sb = shingles(a), shingles(b)
    union = len(sa | sb)
    return len(sa & sb) / union if union else 0.0


def label(j):
    return "near duplicate" if j >= 0.8 else "similar" if j >= 0.5 else "not similar"


# ---------------------------------------------------------------- build

def build_demo():
    rng = random.Random(SEED)
    docs = {}            # file name -> text
    expected = []        # (doc a, doc b, intended relationship)
    n = 0

    def add(name, text):
        nonlocal n
        n += 1
        fname = f"{n:02d}_{name}.txt"
        docs[fname] = text.strip() + "\n"
        return fname

    names = list(BASES)
    for idx, key in enumerate(names):
        orig = add(key, BASES[key])
        if key in ("hash_tables", "masala_dosa"):
            expected.append((orig, add(f"{key}_exact_copy", BASES[key]), "exact copy"))
        expected.append((orig, add(f"{key}_light_edit", substitute(BASES[key], 0.15, rng)), "light edit: ~15% of swappable words changed"))
        if key in ("climate_agriculture", "tech_fest", "binary_search"):
            medium = drop_sentences(substitute(BASES[key], 0.4, rng), 1, rng)
            expected.append((orig, add(f"{key}_medium_edit", medium), "medium edit: ~40% swapped, 1 sentence removed"))
        if key in ("laptop_review", "masala_dosa"):
            heavy = drop_sentences(substitute(BASES[key], 0.9, rng), 2, rng)
            expected.append((orig, add(f"{key}_heavy_edit", heavy), "heavy edit: ~90% swapped, 2 sentences removed"))
        if key in PARAPHRASES:
            expected.append((orig, add(f"{key}_paraphrase", PARAPHRASES[key]), "paraphrase: same meaning, new wording"))
        if key in ("tech_fest", "binary_search"):
            other = names[(idx + 1) % len(names)]
            mixed = half(BASES[key], True) + " " + half(BASES[other], False)
            f = add(f"{key}_half_copied", mixed)
            expected.append((orig, f, f"partial copy: first half of {key}"))
            expected.append((("original of", other), f, f"partial copy: second half of {other}"))
    for key, text in UNRELATED.items():
        add(key, text)

    # an original added later in the loop is only known now
    original = {f[3:-4]: f for f in docs if f[3:-4] in BASES}
    expected = [(original[a[1]] if isinstance(a, tuple) else a, b, why) for a, b, why in expected]
    return docs, expected


def write_set(folder, docs):
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.txt"):
        old.unlink()
    for name, text in docs.items():
        (folder / name).write_text(text, encoding="utf-8")


def main():
    rng = random.Random(SEED + 1)
    docs, expected = build_demo()
    write_set(ROOT / "demo", docs)

    lines = [
        "# Demo set: expected relationships",
        "",
        "Generated by `data/make_demo.py`. Similarity is exact Jaccard on 2-word shingles",
        "(the engine default); labels use near duplicate >= 0.8, similar >= 0.5.",
        "Every pair not listed is unrelated (Jaccard close to 0).",
        "",
        "| Document A | Document B | Made by | Jaccard | Label |",
        "| --- | --- | --- | --- | --- |",
    ]
    for a, b, why in sorted(expected, key=lambda x: -jaccard(docs[x[0]], docs[x[1]])):
        j = jaccard(docs[a], docs[b])
        lines.append(f"| {a} | {b} | {why} | {j:.3f} | {label(j)} |")
    lines += [
        "",
        "Paraphrases score low on purpose: the method detects copied wording, not copied meaning.",
        "",
    ]
    (ROOT / "demo" / "EXPECTED.md").write_text("\n".join(lines), encoding="utf-8")

    queries = {
        "query_hash_tables_edited.txt": substitute(BASES["hash_tables"], 0.3, rng),
        "query_dosa_first_half.txt": half(BASES["masala_dosa"], True),
        "query_unrelated_weather.txt": (
            "Tomorrow will be partly cloudy with a chance of light showers in the evening. "
            "Temperatures will stay between twenty one and twenty nine degrees."
        ),
    }
    write_set(ROOT / "demo_queries", {k: v.strip() + "\n" for k, v in queries.items()})

    edge = ROOT / "edge"
    edge.mkdir(exist_ok=True)
    for old in edge.iterdir():
        old.unlink()
    base = BASES["binary_search"]
    (edge / "01_normal.txt").write_text(base + "\n", encoding="utf-8")
    (edge / "02_uppercase_copy.txt").write_text(base.upper() + "\n", encoding="utf-8")
    (edge / "03_windows_line_endings.txt").write_bytes(("\r\n".join(sentences(base)) + "\r\n").encode())
    (edge / "04_extra_punctuation.txt").write_text(
        base.replace(" ", " -- ").replace(".", "!!!") + "\n", encoding="utf-8")
    (edge / "05_unicode_mixed.txt").write_text(
        "Binary search ಬೈನರಿ ಹುಡುಕಾಟ बाइनरी खोज finds a value in a sorted array — café naïve “quotes”.\n",
        encoding="utf-8")
    (edge / "06_one_word.txt").write_text("hello\n", encoding="utf-8")
    (edge / "07_empty.txt").write_text("", encoding="utf-8")
    (edge / "08_punctuation_only.txt").write_text("?!... --- ***\n", encoding="utf-8")
    (edge / "09_binary.bin").write_bytes(bytes(range(256)))
    (edge / "10_repeated_line.txt").write_text(("the same line again " * 200).strip() + "\n", encoding="utf-8")
    (ROOT / "EDGE_CASES.md").write_text(
        "# Edge-case inputs (data/edge)\n\n"
        "Run `engine/finder -d data/edge`. Expected:\n\n"
        "- `07_empty.txt`, `08_punctuation_only.txt` and `09_binary.bin` are skipped with a\n"
        "  warning each; the run still succeeds.\n"
        "- `01`, `02`, `03` and `04` have Jaccard 1.0 with each other: case, line endings and\n"
        "  punctuation are ignored.\n"
        "- `05_unicode_mixed.txt`: non-ASCII letters act as separators, so only the English words count.\n"
        "- `06_one_word.txt` is shorter than k, so it becomes a single shingle.\n"
        "- `10_repeated_line.txt` repeats one line 200 times; its set has only 4 distinct shingles.\n",
        encoding="utf-8")

    print(f"demo: {len(docs)} documents, {len(expected)} expected relationships -> data/demo/EXPECTED.md")
    print(f"demo_queries: {len(queries)} documents; edge: 10 inputs")


if __name__ == "__main__":
    main()
