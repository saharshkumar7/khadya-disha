"""Fetch the first N Hindi test clips of Google's FLEURS dataset (real speakers, CC BY 4.0).

Streams the archive and stops early, so only part of the 250 MB file is downloaded. Clips are taken in
archive order, not chosen. They go to eval/speech/fleurs/, which is git-ignored.
    python -X utf8 tools/get_fleurs.py [count]
"""
import csv
import io
import json
import pathlib
import sys
import tarfile
import urllib.request

BASE = "https://huggingface.co/datasets/google/fleurs/resolve/main/data/hi_in/"
OUT = pathlib.Path(__file__).resolve().parents[1] / "eval" / "speech" / "fleurs"
want = int(sys.argv[1]) if len(sys.argv) > 1 else 80
OUT.mkdir(parents=True, exist_ok=True)

rows = {}
text = urllib.request.urlopen(BASE + "test.tsv", timeout=60).read().decode("utf-8")
for r in csv.reader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE):
    rows[r[1]] = {"file": r[1], "sentence": r[0], "text": r[2], "seconds": round(int(r[5]) / 16000, 1), "gender": r[6].lower()}

got = []
with urllib.request.urlopen(BASE + "audio/test.tar.gz", timeout=120) as f, tarfile.open(fileobj=f, mode="r|gz") as tar:
    for m in tar:
        name = pathlib.PurePosixPath(m.name).name
        if not m.isfile() or name not in rows or m.size > 5_000_000:
            continue
        (OUT / name).write_bytes(tar.extractfile(m).read())
        got.append(rows[name])
        if len(got) >= want:
            break
(OUT / "index.json").write_text(json.dumps(got, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(got), "clips,", round(sum(g["seconds"] for g in got) / 60, 1), "minutes,", {g: sum(x["gender"] == g for x in got) for g in {x["gender"] for x in got}}, len({g["sentence"] for g in got}), "different sentences")
