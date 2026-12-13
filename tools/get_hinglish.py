"""Fetch real Hindi-English code-mixed clips from openSLR 104 (MUCS 2021 test set, CC BY-SA 4.0).

The set is recorded software tutorials, so the words are technical, but the code-mixing is natural.
Takes segments from the middle of each recording: the openings are all the same welcome line.
    python -X utf8 tools/get_hinglish.py [clips] [per_recording]
"""
import io
import json
import pathlib
import sys
import tarfile
import tempfile
import urllib.request
import wave

URL = "https://www.openslr.org/resources/104/Hindi-English_test.tar.gz"
OUT = pathlib.Path(__file__).resolve().parents[1] / "eval" / "speech" / "hinglish"
want, per = int(sys.argv[1]) if len(sys.argv) > 1 else 80, int(sys.argv[2]) if len(sys.argv) > 2 else 2
OUT.mkdir(parents=True, exist_ok=True)

with tempfile.TemporaryDirectory(prefix="khadya_slr_") as tmp:
    tmp, meta = pathlib.Path(tmp), {}
    with urllib.request.urlopen(URL, timeout=120) as f, tarfile.open(fileobj=f, mode="r|gz") as tar:
        for m in tar:
            p = pathlib.PurePosixPath(m.name)
            if not m.isfile() or p.name.startswith("._"):
                continue
            if p.suffix == ".wav":
                (tmp / p.name).write_bytes(tar.extractfile(m).read())
            elif p.name in ("segments", "text", "wav.scp", "utt2spk"):
                meta[p.name] = tar.extractfile(m).read().decode("utf-8")
    print({k: len(v.splitlines()) for k, v in meta.items()}, len(list(tmp.glob("*.wav"))), "recordings", flush=True)
    text = dict(l.split(" ", 1) for l in meta["text"].splitlines() if " " in l)
    by = {}
    for l in meta["segments"].splitlines():
        utt, rec, a, b = l.split()
        a, b, t = float(a), float(b), text.get(utt, "")
        dev, rom = any("ऀ" <= c <= "ॿ" for c in t), any(c.isascii() and c.isalpha() for c in t)
        if 2.5 <= b - a <= 12 and dev and rom and len(t.split()) >= 5:      # must really mix both languages
            by.setdefault(rec, []).append((utt, a, b, t.strip()))
    by = {rec: v[len(v) // 3::max(1, len(v) // (3 * per))] for rec, v in by.items()}
    files, index = {p.stem: p for p in tmp.glob("*.wav")}, []
    for k in range(per):
        for rec in sorted(by):
            if k < len(by[rec]) and rec in files and len(index) < want:
                utt, a, b, t = by[rec][k]
                with wave.open(str(files[rec])) as w:
                    w.setpos(int(a * w.getframerate())); data = w.readframes(int((b - a) * w.getframerate())); par = w.getparams()
                with wave.open(str(OUT / f"{utt}.wav"), "wb") as o:
                    o.setparams(par); o.writeframes(data)
                index.append({"file": f"{utt}.wav", "recording": rec, "text": t, "seconds": round(b - a, 1)})
(OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(index), "clips from", len({i["recording"] for i in index}), "recordings,", round(sum(i["seconds"] for i in index) / 60, 1), "minutes")
for i in index[:4]:
    print(i["text"])
