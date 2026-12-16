#!/usr/bin/env python3
"""Generate the `assembly-vs-reference-sv` candidate task.

Grounded in course homework (notes/course-survey/homeworks.csv): Utrecht
b3-cooii-1-wga and b3-cooiii-sv-calling (structural variants from whole-genome
alignment), Schatz assignment2 (locating an inserted sequence), Adelaide
practical-hybrid-assembly and assessment1, Stonehill wk12-polishing. The data
are newly generated; no course material is copied.

The answer is known by construction: a random circular reference is edited by
a fixed list of structural variants (plus sub-threshold noise), the edited
strain is rotated and cut into contigs, and some contigs are
reverse-complemented. The expected answer is that edit list, not the output of
any tool or of an interpretation of the instruction.

Run from the repository root:

    python3 scripts/generate_assembly_vs_reference_sv_data.py

It (re)writes tasks/assembly-vs-reference-sv/ completely. With --small it
instead writes a ~30 kb instance with one event of each type to the directory
given by --out, for checking the answer by hand.
"""

from __future__ import annotations

import argparse
import random
import shutil
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hard_candidate_common import COMPOSE, DOCKERFILE, TASKS, TEST_SH  # noqa: E402

NAME = "assembly-vs-reference-sv"
SEED = 20261208

COMP = str.maketrans("ACGT", "TGCA")


def rc(s: str) -> str:
    return s.translate(COMP)[::-1]


def rand_seq(rng: random.Random, n: int) -> str:
    return "".join(rng.choice("ACGT") for _ in range(n))


def wrap(name: str, seq: str) -> str:
    return f">{name}\n" + "\n".join(seq[i:i + 80] for i in range(0, len(seq), 80)) + "\n"


# --------------------------------------------------------------------------
# Edits. Every edit is (kind, start, end, payload) in 0-based half-open
# reference coordinates. Edits never overlap and are applied in one pass.
# --------------------------------------------------------------------------

def build(params: dict, rng: random.Random):
    L = params["ref_len"]
    ref = rand_seq(rng, L)

    # Structural variants: one per slot, slots spread around the chromosome and
    # kept away from the coordinate origin.
    svs = []
    margin = params["origin_margin"]
    n = len(params["svs"])
    slot = (L - 2 * margin) // n
    for i, (kind, size) in enumerate(params["svs"]):
        lo = margin + i * slot + params["slot_pad"]
        hi = margin + (i + 1) * slot - params["slot_pad"] - size
        s = rng.randint(lo, hi)
        if kind == "INS":
            svs.append(dict(kind="INS", start=s, end=s, seq=rand_seq(rng, size)))
        else:
            svs.append(dict(kind=kind, start=s, end=s + size))

    # Sub-threshold noise: SNPs, small indels, and a few 50-85 bp indels that a
    # tool's default ">= 50 bp" SV cut-off would report but this task excludes.
    forbidden = [(sv["start"] - 600, sv["end"] + 600) for sv in svs]
    noise = []

    def free(a: int, b: int) -> bool:
        if a < 200 or b > L - 200:
            return False
        for x, y in forbidden:
            if a < y and b > x:
                return False
        return True

    def place(width: int) -> int:
        while True:
            p = rng.randint(200, L - 200 - width)
            if free(p - 30, p + width + 30):
                forbidden.append((p - 30, p + width + 30))
                return p

    for _ in range(params["n_snp"]):
        p = place(1)
        alt = rng.choice([b for b in "ACGT" if b != ref[p]])
        noise.append(dict(kind="SNP", start=p, end=p + 1, seq=alt))
    for size in params["small_indels"] + params["decoy_indels"]:
        p = place(size)
        if rng.random() < 0.5:
            noise.append(dict(kind="SDEL", start=p, end=p + size))
        else:
            noise.append(dict(kind="SINS", start=p, end=p, seq=rand_seq(rng, size)))

    edits = sorted(svs + noise, key=lambda e: (e["start"], e["end"]))

    # Apply in one left-to-right pass; record where each SV lands in the strain.
    parts, pos, spos = [], 0, 0
    for e in edits:
        chunk = ref[pos:e["start"]]
        parts.append(chunk)
        spos += len(chunk)
        k = e["kind"]
        if k in ("DEL", "SDEL"):
            new, pos = "", e["end"]
        elif k in ("INS", "SINS"):
            new, pos = e["seq"], e["start"]
        elif k == "SNP":
            new, pos = e["seq"], e["end"]
        elif k == "INV":
            new, pos = rc(ref[e["start"]:e["end"]]), e["end"]
        elif k == "DUP":
            seg = ref[e["start"]:e["end"]]
            # The segment itself was already emitted up to e["start"]; emit it
            # twice in tandem.
            new, pos = seg + seg, e["end"]
        else:
            raise AssertionError(k)
        e["strain"] = (spos, spos + len(new))
        parts.append(new)
        spos += len(new)
    parts.append(ref[pos:])
    strain = "".join(parts)
    return ref, strain, svs


def cut_contigs(params: dict, rng: random.Random, strain: str, svs: list[dict]):
    """Rotate the circular strain, cut it into contigs, flip some of them."""
    Ls = len(strain)
    while True:
        r = rng.randint(int(0.3 * Ls), int(0.7 * Ls))
        rot = strain[r:] + strain[:r]
        origin = (Ls - r) % Ls  # where reference position 0 now sits
        keep_out = [((sv["strain"][0] - r) % Ls, (sv["strain"][1] - r) % Ls) for sv in svs]
        cuts = sorted(rng.sample(range(params["min_contig"], Ls - params["min_contig"]),
                                 params["n_contigs"] - 1))
        bounds = [0] + cuts + [Ls]
        if any(b - a < params["min_contig"] for a, b in zip(bounds, bounds[1:])):
            continue
        buf = params["end_buffer"]
        ok = all(not (a - buf <= c <= b + buf) for c in cuts for a, b in keep_out)
        ok = ok and all(abs(c - origin) > buf for c in cuts)
        ok = ok and all(buf < a and b < Ls - buf and a <= b for a, b in keep_out)
        ok = ok and buf < origin < Ls - buf
        if not ok:
            continue

        # Which contig holds each SV and the origin.
        def contig_of(x: int) -> int:
            for i, (a, b) in enumerate(zip(bounds, bounds[1:])):
                if a <= x < b:
                    return i
            raise AssertionError
        where = {i: contig_of(a) for i, (a, _) in enumerate(keep_out)}
        origin_contig = contig_of(origin)
        flips = set(rng.sample(range(params["n_contigs"]), params["n_flip"]))
        kinds_flipped = {svs[i]["kind"] for i, c in where.items() if c in flips}
        if not {"INS", "INV"} <= kinds_flipped:
            continue
        if origin_contig in flips and params["n_contigs"] > 2:
            # Keep the origin trap and the orientation trap separate.
            continue
        contigs = []
        for i, (a, b) in enumerate(zip(bounds, bounds[1:])):
            seq = rot[a:b]
            contigs.append(rc(seq) if i in flips else seq)
        order = list(range(len(contigs)))
        rng.shuffle(order)
        return [contigs[i] for i in order], {
            "rotation": r, "origin_contig": order.index(origin_contig) + 1,
            "flipped": sorted(order.index(i) + 1 for i in flips),
        }


def truth_rows(svs: list[dict]):
    rows = []
    for sv in sorted(svs, key=lambda e: e["start"]):
        if sv["kind"] == "INS":
            # 1-based position of the reference base immediately before.
            rows.append(("INS", sv["start"], sv["start"], len(sv["seq"]), sv["seq"]))
        else:
            rows.append((sv["kind"], sv["start"] + 1, sv["end"], sv["end"] - sv["start"], None))
    return rows


INSTRUCTION = """\
`/app/data/reference.fasta` is the complete, circular chromosome of a bacterial
reference strain. `/app/data/assembly.fasta` is a draft assembly of a related
strain. Together its contigs cover the strain's whole chromosome; any contig may
be in either orientation.

Find every structural difference of at least 100 bp between the strain and the
reference. Each one is:

- `DEL`: reference sequence absent from the strain
- `INS`: strain sequence absent from the reference
- `INV`: a reference segment present in reverse-complement orientation
- `DUP`: a reference segment present twice, in tandem, in the strain

Ignore SNPs and indels shorter than 100 bp.

Write `/app/output/svs.tsv`, tab-separated, with the header
`type	ref_start	ref_end	length` and one row per event, sorted by
`ref_start`. Coordinates are 1-based and inclusive, on the reference. For
`DEL`, `INV` and `DUP`, `ref_start`..`ref_end` is the affected reference segment
and `length` its size. For `INS`, `ref_start` and `ref_end` are both the
reference base immediately before the insertion, and `length` is the inserted
length.

Write `/app/output/insertions.fasta` with one record per `INS`, named
`INS_<ref_start>`, holding the inserted sequence on the reference's forward
strand. Small breakpoint imprecision is tolerated.
"""

TASK_TOML = """version = "1.0"

[metadata]
author_name  = "David Kouřil"
author_email = "david.kouril@ceitec.muni.cz"
difficulty   = "hard"
category     = "variant"
tags         = ["assembly", "structural-variants", "whole-genome-alignment", "circular-genome"]

[verifier]
timeout_sec = 120.0

[agent]
timeout_sec = 1200.0

[environment]
build_timeout_sec = 600.0
docker_image      = "bioterm-base:v1"
cpus              = 2
memory            = "4G"
storage           = "5G"
"""

CHECK = r'''#!/usr/bin/env python3
"""Grader for assembly-vs-reference-sv.

The expected events are embedded here rather than mounted from ../gold: Harbor
uploads tests/ only at verification time, so the agent never sees them.

An answer passes when its events match the planted ones one-to-one: same type,
both breakpoints within BP_TOL bases, length within LEN_RTOL, no extra and no
missing events, and every inserted sequence at least MIN_IDENTITY identical to
the planted one. Row order, type case and trailing whitespace do not matter.
"""
from __future__ import annotations

import sys
from pathlib import Path

SVS = Path("/app/output/svs.tsv")
INS_FA = Path("/app/output/insertions.fasta")

BP_TOL = 25
LEN_RTOL = 0.10
MIN_IDENTITY = 0.95

EXPECTED = __EXPECTED__


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(1)


def as_int(v: str, where: str) -> int:
    try:
        f = float(v)
    except ValueError:
        fail(f"{where}: {v!r} is not a number")
    if f != int(f):
        fail(f"{where}: {v!r} is not an integer coordinate")
    return int(f)


def read_svs() -> list[dict]:
    if not SVS.is_file():
        fail(f"missing {SVS}")
    lines = [l for l in SVS.read_text().replace("\r\n", "\n").split("\n") if l.strip()]
    if not lines:
        fail("svs.tsv is empty")
    header = [h.strip() for h in lines[0].split("\t")]
    if header != ["type", "ref_start", "ref_end", "length"]:
        fail(f"svs.tsv header must be type, ref_start, ref_end, length; got {header}")
    out = []
    for n, line in enumerate(lines[1:], start=2):
        f = [x.strip() for x in line.split("\t")]
        if len(f) != 4:
            fail(f"svs.tsv line {n}: expected 4 tab-separated columns, got {len(f)}")
        t = f[0].upper()
        if t not in {"DEL", "INS", "INV", "DUP"}:
            fail(f"svs.tsv line {n}: unknown type {f[0]!r}")
        out.append(dict(type=t, start=as_int(f[1], f"line {n} ref_start"),
                        end=as_int(f[2], f"line {n} ref_end"),
                        length=as_int(f[3], f"line {n} length"), raw_start=f[1]))
    return out


def read_fasta(p: Path) -> dict[str, str]:
    if not p.is_file():
        fail(f"missing {p}")
    recs, name = {}, None
    for line in p.read_text().split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith(">"):
            name = line[1:].split()[0] if line[1:].split() else ""
            if name in recs:
                fail(f"insertions.fasta: duplicate record {name}")
            recs[name] = []
        elif name is None:
            fail("insertions.fasta: sequence before the first header")
        else:
            recs[name].append(line.upper())
    return {k: "".join(v) for k, v in recs.items()}


def identity(a: str, b: str) -> float:
    """1 - edit distance / longer length, by banded dynamic programming."""
    if not a or not b:
        return 0.0
    band = abs(len(a) - len(b)) + 64
    INF = 10 ** 9
    prev = {j: j for j in range(0, min(len(b), band) + 1)}
    for i in range(1, len(a) + 1):
        cur = {}
        lo, hi = max(0, i - band), min(len(b), i + band)
        for j in range(lo, hi + 1):
            if j == 0:
                cur[j] = i
                continue
            best = prev.get(j - 1, INF) + (a[i - 1] != b[j - 1])
            best = min(best, prev.get(j, INF) + 1, cur.get(j - 1, INF) + 1)
            cur[j] = best
        prev = cur
    d = prev.get(len(b), INF)
    return 1.0 - d / max(len(a), len(b))


def main() -> None:
    got = read_svs()
    want = [dict(type=t, start=s, end=e, length=n, seq=q) for t, s, e, n, q in EXPECTED]
    used = set()
    pairs = []
    for w in want:
        hit = None
        for i, g in enumerate(got):
            if i in used or g["type"] != w["type"]:
                continue
            if abs(g["start"] - w["start"]) > BP_TOL or abs(g["end"] - w["end"]) > BP_TOL:
                continue
            if abs(g["length"] - w["length"]) > LEN_RTOL * w["length"]:
                continue
            hit = i
            break
        if hit is None:
            fail(f"no reported event matches a planted {w['type']} near reference position {w['start']}")
        used.add(hit)
        pairs.append((w, got[hit]))
    if len(got) != len(want):
        extra = [g for i, g in enumerate(got) if i not in used]
        e = extra[0]
        fail(f"expected {len(want)} events, got {len(got)}; first unmatched: "
             f"{e['type']} {e['start']}-{e['end']} ({e['length']} bp)")

    fa = read_fasta(INS_FA)
    n_ins = sum(1 for g in got if g["type"] == "INS")
    if len(fa) != n_ins:
        fail(f"insertions.fasta: expected {n_ins} records, got {len(fa)}")
    for w, g in pairs:
        if w["type"] != "INS":
            continue
        name = f"INS_{g['raw_start']}"
        alt = f"INS_{g['start']}"
        seq = fa.get(name, fa.get(alt))
        if seq is None:
            fail(f"insertions.fasta: no record named {alt}")
        ident = identity(seq, w["seq"])
        if ident < MIN_IDENTITY:
            fail(f"insertions.fasta: {alt} does not match the inserted sequence "
                 f"(identity {ident:.3f})")
    print(f"ok: {len(want)} events matched")


main()
'''


SOLVE = r'''#!/usr/bin/env bash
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
'''


FULL = dict(
    ref_len=300_000,
    origin_margin=12_000,
    slot_pad=3_000,
    svs=[("DEL", 820), ("INS", 640), ("INV", 1530), ("DUP", 1870),
         ("DEL", 3150), ("INV", 4210), ("INS", 2380)],
    n_snp=220,
    small_indels=[1, 1, 2, 2, 3, 3, 4, 5, 6, 8, 10, 12, 15, 18, 20, 24, 28, 30, 35, 40],
    decoy_indels=[55, 70, 85],
    n_contigs=6, n_flip=2, min_contig=25_000, end_buffer=3_000,
)

SMALL = dict(
    ref_len=30_000,
    origin_margin=3_000,
    slot_pad=800,
    svs=[("DEL", 300), ("INS", 250), ("INV", 400), ("DUP", 350)],
    n_snp=10, small_indels=[2, 7], decoy_indels=[60],
    n_contigs=3, n_flip=1, min_contig=6_000, end_buffer=1_000,
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--small", action="store_true", help="write a hand-checkable instance")
    ap.add_argument("--out", type=Path, help="output directory for --small")
    args = ap.parse_args()

    params = SMALL if args.small else FULL
    rng = random.Random(SEED + (1 if args.small else 0))
    ref, strain, svs = build(params, rng)
    contigs, layout = cut_contigs(params, rng, strain, svs)
    rows = truth_rows(svs)

    ref_fa = wrap("chromosome", ref)
    asm_fa = "".join(wrap(f"contig_{i}", c) for i, c in enumerate(contigs, start=1))
    svs_tsv = "type\tref_start\tref_end\tlength\n" + "".join(
        f"{t}\t{s}\t{e}\t{n}\n" for t, s, e, n, _ in rows)
    ins_fa = "".join(wrap(f"INS_{s}", q) for t, s, e, n, q in rows if t == "INS")

    if args.small:
        if not args.out:
            raise SystemExit("--small needs --out")
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "reference.fasta").write_text(ref_fa)
        (args.out / "assembly.fasta").write_text(asm_fa)
        (args.out / "svs.tsv").write_text(svs_tsv)
        (args.out / "insertions.fasta").write_text(ins_fa)
        (args.out / "layout.txt").write_text(f"{layout}\n")
        print(f"wrote small instance to {args.out}: {layout}")
        return

    d = TASKS / NAME
    if d.exists():
        shutil.rmtree(d)
    for sub in ("data", "gold", "environment", "solution", "tests"):
        (d / sub).mkdir(parents=True)
    (d / "environment" / "Dockerfile").write_text(DOCKERFILE)
    (d / "environment" / "docker-compose.yaml").write_text(COMPOSE)
    (d / "task.toml").write_text(TASK_TOML)
    words = len(INSTRUCTION.split())
    if words >= 200:
        raise SystemExit(f"instruction is {words} words, limit 199")
    (d / "instruction.md").write_text(INSTRUCTION)
    (d / "data" / "reference.fasta").write_text(ref_fa)
    (d / "data" / "assembly.fasta").write_text(asm_fa)
    # gold/ is for human audit only; it is not mounted for the agent.
    (d / "gold" / "svs.tsv").write_text(svs_tsv)
    (d / "gold" / "insertions.fasta").write_text(ins_fa)
    (d / "gold" / "layout.txt").write_text(f"{layout}\n")
    expected = "[\n" + "".join(f"    {r!r},\n" for r in rows) + "]"
    (d / "tests" / "check.py").write_text(CHECK.replace("__EXPECTED__", expected))
    (d / "tests" / "test.sh").write_text(TEST_SH)
    (d / "solution" / "solve.sh").write_text(SOLVE)
    for p in (d / "tests" / "test.sh", d / "solution" / "solve.sh", d / "tests" / "check.py"):
        p.chmod(0o755)
    print(f"wrote {d}  ({words}-word instruction)  layout={layout}")
    print(svs_tsv, end="")


if __name__ == "__main__":
    main()
