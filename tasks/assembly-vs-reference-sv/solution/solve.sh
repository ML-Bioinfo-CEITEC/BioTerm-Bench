#!/usr/bin/env bash
# Reference solution. It derives the events from a whole-genome alignment of
# the contigs to the reference (minimap2 -x asm5), independently of how the
# data were generated: orient each contig by its dominant strand, then read
# structural events from long CIGAR indels and from the jumps between
# consecutive alignment blocks, treating the reference as circular.
set -euo pipefail
mkdir -p /app/output
minimap2 -x asm5 -c --secondary=no -t 2 \
    /app/data/reference.fasta /app/data/assembly.fasta > /tmp/aln.paf 2>/tmp/mm2.log
python3 - <<'PY'
COMP = str.maketrans("ACGT", "TGCA")
rc = lambda s: s.translate(COMP)[::-1]
MIN = 100

def fasta(p):
    recs, name = {}, None
    for line in open(p):
        line = line.strip()
        if line.startswith(">"):
            name = line[1:].split()[0]; recs[name] = []
        elif line:
            recs[name].append(line.upper())
    return {k: "".join(v) for k, v in recs.items()}

ref = next(iter(fasta("/app/data/reference.fasta").values()))
L = len(ref)
asm = fasta("/app/data/assembly.fasta")

blocks = {}
for line in open("/tmp/aln.paf"):
    f = line.rstrip("\n").split("\t")
    tags = dict(t.split(":", 2)[0::2] for t in f[12:])
    blocks.setdefault(f[0], []).append(dict(
        qlen=int(f[1]), qs=int(f[2]), qe=int(f[3]), strand=f[4],
        ts=int(f[7]), te=int(f[8]), cg=tags.get("cg", "")))

def tandem(pos, s):
    """If inserting s after 0-based ref index pos-1 makes a tandem copy of a
    reference segment, return that segment's 0-based start, else None."""
    n = len(s)
    lo = max(0, pos - 2 * n)
    left, right = ref[lo:pos], ref[pos:pos + 2 * n]
    query = left + s + right
    local = left + right
    for j in range(0, len(local) - n + 1):
        if local[:j + n] + local[j:] == query:
            return lo + j
    return None

events = []

def add_ins(pos, s):
    j = tandem(pos, s)
    if j is not None:
        events.append(("DUP", j + 1, j + len(s), len(s), None))
    else:
        events.append(("INS", pos, pos, len(s), s))

for name, bl in blocks.items():
    q = asm[name]
    qlen = len(q)
    fwd = sum(b["qe"] - b["qs"] for b in bl if b["strand"] == "+")
    rev = sum(b["qe"] - b["qs"] for b in bl if b["strand"] == "-")
    if rev > fwd:  # look at the contig from the reference's forward strand
        q = rc(q)
        for b in bl:
            b["qs"], b["qe"] = qlen - b["qe"], qlen - b["qs"]
            b["strand"] = "+" if b["strand"] == "-" else "-"
    bl.sort(key=lambda b: b["qs"])

    # Long indels inside an alignment block.
    for b in bl:
        if b["strand"] != "+":
            continue
        t, qq, num = b["ts"], b["qs"], ""
        for ch in b["cg"]:
            if ch.isdigit():
                num += ch; continue
            n = int(num); num = ""
            if ch == "M":
                t += n; qq += n
            elif ch == "I":
                if n >= MIN:
                    add_ins(t, q[qq:qq + n])
                qq += n
            elif ch == "D":
                if n >= MIN:
                    events.append(("DEL", t + 1, t + n, n, None))
                t += n

    # Jumps between consecutive blocks.
    i = 0
    while i < len(bl) - 1:
        a = bl[i]
        if a["strand"] != "+":
            i += 1; continue
        j = i + 1
        while j < len(bl) and bl[j]["strand"] == "-":
            j += 1
        if j == len(bl):
            break
        b = bl[j]
        if j > i + 1:  # forward, reversed, forward: an inversion
            inv = bl[i + 1:j]
            s = min(x["ts"] for x in inv); e = max(x["te"] for x in inv)
            events.append(("INV", s + 1, e, e - s, None))
        else:
            dq = b["qs"] - a["qe"]
            dr = b["ts"] - a["te"]
            if dr < -L // 2:
                dr += L  # across the origin of the circular reference
            if dr >= MIN and dq < MIN:
                s = a["te"]
                events.append(("DEL", s % L + 1, (s + dr - 1) % L + 1, dr, None))
            elif dq >= MIN and abs(dr) < MIN:
                add_ins(a["te"], q[a["qe"]:b["qs"]])
            elif dr <= -MIN:
                events.append(("DUP", b["ts"] + 1, a["te"], a["te"] - b["ts"], None))
        i = j

events.sort(key=lambda e: e[1])
with open("/app/output/svs.tsv", "w") as out:
    out.write("type\tref_start\tref_end\tlength\n")
    for t, s, e, n, _ in events:
        out.write(f"{t}\t{s}\t{e}\t{n}\n")
with open("/app/output/insertions.fasta", "w") as out:
    for t, s, e, n, seq in events:
        if t == "INS":
            out.write(f">INS_{s}\n{seq}\n")
PY
