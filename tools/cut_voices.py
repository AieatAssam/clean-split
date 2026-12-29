"""Cuts the recorded takes into one file per line, using the word timings that came with them, and gives them the radio sound.
python3 tools/cut_voices.py TAKES.json   (a list of {url, words, ids, radio})  -> assets/voice/<id>.mp3 and assets/game/sound/S_<id>.wav"""
import json, re, sys, subprocess, pathlib
R = pathlib.Path(__file__).resolve().parent.parent; T = R/"assets/voice/takes"; T.mkdir(parents=True, exist_ok=True)
RADIO = "highpass=f=260,lowpass=f=4200,acompressor=threshold=-20dB:ratio=4:attack=4:release=90,"; ROOM = "highpass=f=90,acompressor=threshold=-20dB:ratio=2.5,"
for k in json.load(open(sys.argv[1])):
    src = T/f"{k['ids'][0]}-{k['ids'][-1]}.mp3"
    if not src.exists(): subprocess.run(["curl", "-fsS", "-o", src, k["url"]], check=True)
    lines, cur, tag, was = [], [], False, 0.
    for w in k["words"]:  # square brackets hold directions, never speech; "[long pause]" ends a line
        t = w["text"]
        if t.startswith("["): tag = True; pause = t == "[long"
        if not tag: cur.append(w)
        elif pause and t == "pause]" and cur: lines.append(cur); cur = []
        if t.endswith("]"): tag = False
    if cur: lines.append(cur)
    assert len(lines) == len(k["ids"]), (len(lines), k["ids"])
    for i, (L, n) in enumerate(zip(lines, k["ids"])):
        a = max(0, L[0]["start"]-.10); b = L[-1]["end"]+.55
        if i+1 < len(lines): b = min(b, lines[i+1][0]["start"]-.12)
        # G27's word marks start on the final consonant of "split".
        if n == "G27" and src.name == "G16-G27.mp3":
            a, b = 21.97, 24.56
        f = f"atrim={a}:{b},asetpts=PTS-STARTPTS,"+(RADIO if k["radio"] else ROOM)+f"loudnorm=I=-18:TP=-2:LRA=7,areverse,silenceremove=start_periods=1:start_duration=0.02:start_threshold=-46dB,adelay=60,afade=t=in:d=0.1,areverse,asetpts=N/SR/TB,afade=t=in:d=0.02"
        out = R/f"assets/game/sound/S_{n}.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", f, "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", out], check=True)
        loud = float(re.search(r'mean_volume: ([-\d.]+)', subprocess.run(["ffmpeg", "-hide_banner", "-i", out, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr)[1]); assert -30 < loud < -10, (n, loud, "this line is silent or far too loud")
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout); print(n, f"{d:.1f}s {loud:.0f} dB", " ".join(w["text"] for w in L))
