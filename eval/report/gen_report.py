"""Comparison report in aircaps.ai style (HTML -> PDF via headless Chrome).
Figures copied from the scoring runs of 2026-12-09; latency read from latency_summary.py output.
usage: gen_report.py out.html v3.json latency.json"""
import json, sys
from pathlib import Path

OUT = Path(sys.argv[1])
V3 = json.loads(Path(sys.argv[2]).read_text())
LAT = json.loads(Path(sys.argv[3]).read_text())
ICON = "aircaps-icon-96.png"

PROVIDERS = ["AirCaps A5S Async", "Speechmatics Enhanced", "Parakeet TDT 0.6B v3"]
SHORT = ["AirCaps", "Speechmatics", "Parakeet 0.6B v3"]

# (title, set, size, metric, values in PROVIDERS order, note)
SETS = [
    ("Multi-speaker meetings", "DAI English", "48 recordings · 2 h", "ORC-WER", [5.10, 13.76, 14.35], ""),
    ("Indian-accented English", "Monsoon en-IN", "2,102 clips · 5.6 h", "WER", [3.68, 4.69, V3["monsoon_wer"]], ""),
    ("Accented conversational English", "EdAcc", "9,289 clips · 16.9 h", "WER", [16.13, 19.00, 17.34],
     ""),
    ("Mandarin ↔ English", "ASCEND", "1,315 clips · 0.9 h", "MER", [10.47, 16.73, V3["ascend_mer"]],
     "Parakeet v3 does not support Mandarin."),
    ("Spanish ↔ English, whole conversations", "Bangor Miami", "11 recordings · 5.6 h", "tcORC-WER",
     [25.83, 32.25, 37.81], ""),
    ("French ↔ English", "CS-FLEURS fra-eng", "307 clips · 0.8 h", "WER", [13.88, 19.02, 17.92],
     ""),
    ("Spanish ↔ English", "CS-FLEURS spa-eng", "320 clips · 1.0 h", "WER", [6.73, 8.12, 10.08],
     ""),
]
FILLERS = [("AirCaps A5S Async", 91.2, 78.6), ("Speechmatics Enhanced", 71.3, 89.4),
           ("Parakeet TDT 0.6B v3", V3["fill_recall"], V3["fill_precision"])]


def f1(v):
    return f"{v:.1f}"


def rel(vals):
    return round(100 * (1 - vals[0] / vals[1]))


def panel(title, name, size, metric, vals, note):
    vmax = max(vals)
    rows = "".join(
        f'<div class="bar-row{" us" if i == 0 else ""}"><span class="bar-name">{SHORT[i]}</span>'
        f'<span class="bar-track"><span class="bar-fill" style="width:{100 * v / vmax:.1f}%"></span></span>'
        f'<span class="bar-val">{f1(v)}</span></div>' for i, v in enumerate(vals))
    return f"""<div class="panel">
  <div class="label dot">{name} · {size}</div>
  <div class="ptitle">{title}</div>
  <div class="metric">{metric} %, lower is better</div>
  <div class="bars">{rows}</div>
  <div class="pfoot"><b>{rel(vals)}% fewer errors</b> than Speechmatics.{(" " + note) if note else ""}</div>
</div>"""


def table_rows():
    out = []
    for title, name, size, metric, vals, note in SETS:
        best = min(vals)
        cells = "".join(f'<td class="num{" best" if v == best else ""}">{f1(v)}</td>' for v in vals)
        out.append(f"<tr><td><b>{name}</b><br><span class='muted'>{title}</span></td><td>{metric}</td>{cells}</tr>")
        if name == "DAI English":
            out.append("<tr><td><span class='muted'>DAI English, who said what</span></td><td>cpWER</td>"
                       "<td class='num best'>5.1</td><td class='num'>14.0</td><td class='num na'>no speaker labels</td></tr>")
    return "\n".join(out)


def filler_rows():
    return "\n".join(f"<tr><td>{p}</td><td class='num'>{f1(r)}</td><td class='num'>{f1(pr)}</td></tr>" for p, r, pr in FILLERS)


def lat_rows():
    out = []
    for key, label in [("short", "Clips of 4–20 s (Monsoon, mean {a} s)"), ("dai", "Conversations (DAI, mean {a} s)"),
                       ("miami", "Long conversations (Miami, mean {a} s)")]:
        a, s = LAT["aircaps"].get(key), LAT["speechmatics"].get(key)
        if not a or not s or a['n'] != s['n']:
            continue
        mins = lambda x: f"{x:.1f} s" if x < 90 else f"{x / 60:.1f} min"
        out.append(f"<tr><td>{label.format(a=round(a['audio_s_mean']))}</td><td class='num'>{a['n']}</td>"
                   f"<td class='num{' best' if a['p50'] <= s['p50'] else ''}'>{mins(a['p50'])}</td><td class='num'>{mins(s['p50'])}</td>"
                   f"<td class='num{' best' if a['p90'] <= s['p90'] else ''}'>{mins(a['p90'])}</td><td class='num'>{mins(s['p90'])}</td>"
                   f"<td class='num{' best' if a['rtf_total'] <= s['rtf_total'] else ''}'>{a['rtf_total']:.3f}</td><td class='num'>{s['rtf_total']:.3f}</td></tr>")
    return "\n".join(out)


cs = [rel(s[4]) for s in SETS if s[1] in ("ASCEND", "Bangor Miami", "CS-FLEURS fra-eng", "CS-FLEURS spa-eng")]
sa, ss = LAT["aircaps"]["short"], LAT["speechmatics"]["short"]

CSS = """
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&display=swap');
@page { size: Letter; margin: 0; }
:root { --paper:#f3f0e7; --paper-2:#ebe7db; --paper-3:#f8f6f0; --ink:#1b1a17; --ink-2:#46443e; --muted:#7a776d;
  --rule:rgba(27,26,23,.13); --rule-2:rgba(27,26,23,.26); --accent:#4c3a91; --accent-soft:rgba(76,58,145,.08);
  --display:"Newsreader", Georgia, serif; --sans:"DM Sans","Helvetica Neue",Arial,sans-serif; --mono:"IBM Plex Mono",ui-monospace,Menlo,monospace; }
* { box-sizing:border-box; margin:0; }
html, body { background:var(--paper); }
body { font-family:var(--sans); color:var(--ink); font-size:9.4pt; line-height:1.45; -webkit-print-color-adjust:exact; print-color-adjust:exact; }
.page { width:8.5in; height:11in; padding:0.5in 0.6in 0.45in; position:relative; overflow:hidden; break-after:page; }
.page:last-child { break-after:auto; }
.glow { position:absolute; inset:0 0 auto 0; height:3.6in; z-index:-1;
  background: radial-gradient(55% 80% at 0% 0%, rgba(200,182,242,.55), transparent 70%), radial-gradient(50% 70% at 100% 0%, rgba(247,196,168,.45), transparent 70%); }
.top { display:flex; justify-content:space-between; align-items:center; padding-bottom:10px; border-bottom:1px solid var(--rule-2); }
.brand { display:flex; align-items:center; gap:8px; font:400 15pt/1 var(--display); letter-spacing:-.01em; }
.brand img { width:20px; height:20px; border-radius:5px; }
.brand em { color:var(--accent); }
.eyebrow { font:500 7.4pt/1.3 var(--mono); letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
.eyebrow b { color:var(--accent); font-weight:500; }
h1 { font:400 24pt/1.04 var(--display); letter-spacing:-.025em; margin:10px 0 6px; font-variation-settings:"opsz" 72; }
h1 em { font-style:italic; }
.lede { font-size:10.4pt; color:var(--ink-2); max-width:6.2in; }
.stats { display:grid; grid-template-columns:repeat(3,1fr); gap:22px; margin:8px 0 4px; border-top:1px solid var(--rule-2); }
.stat { padding-top:10px; }
.stat b { display:block; font:400 22pt/1 var(--display); letter-spacing:-.03em; color:var(--accent); }
.stat b small { font:500 9pt var(--sans); color:var(--muted); letter-spacing:0; }
.stat p { font-size:8.6pt; color:var(--ink-2); margin-top:5px; }
h2 { font:400 15pt/1.15 var(--display); letter-spacing:-.015em; margin:4px 0 8px; }
h2 em { font-style:italic; color:var(--accent); }
h3 { font:600 9.4pt/1.3 var(--sans); margin:10px 0 4px; }
.grid { display:grid; grid-template-columns:1fr 1fr; gap:4px 22px; }
.panel { border-top:1px solid var(--rule-2); padding-top:5px; break-inside:avoid; }
.label { font:500 7.6pt/1.3 var(--sans); color:var(--muted); }
.label.dot::before { content:""; display:inline-block; width:5px; height:5px; margin-right:7px; background:var(--accent); vertical-align:1px; }
.ptitle { font:400 12pt/1.2 var(--display); letter-spacing:-.01em; margin-top:2px; }
.metric { font:500 7.2pt var(--mono); color:var(--muted); text-transform:uppercase; letter-spacing:.06em; margin-top:2px; }
.bars { display:grid; gap:2px; margin-top:4px; }
.bar-row { display:grid; grid-template-columns:96px 1fr 30px; align-items:center; gap:8px; font-size:8.2pt; }
.bar-name { color:var(--ink-2); white-space:nowrap; }
.bar-track { height:7px; background:rgba(27,26,23,.06); display:block; }
.bar-fill { display:block; height:100%; background:rgba(27,26,23,.3); }
.bar-row.us .bar-name, .bar-row.us .bar-val { color:var(--accent); font-weight:600; }
.bar-row.us .bar-fill { background:var(--accent); }
.bar-val { font-weight:500; text-align:right; color:var(--muted); font-variant-numeric:tabular-nums; }
.pfoot { font-size:7.6pt; color:var(--muted); margin-top:3px; }
.pfoot b { color:var(--ink); font-weight:600; }
.note { font-size:7.6pt; color:var(--muted); margin-top:6px; padding-top:5px; border-top:1px solid var(--rule); }
code { font:400 7.6pt var(--mono); background:var(--paper-2); padding:0 3px; }
table { width:100%; border-collapse:collapse; font-size:8.5pt; margin:2px 0 8px; }
th { text-align:left; font:500 7pt var(--mono); text-transform:uppercase; letter-spacing:.05em; color:var(--muted); border-bottom:1px solid var(--rule-2); padding:4px 5px; vertical-align:bottom; }
td { border-bottom:1px solid var(--rule); padding:4px 5px; vertical-align:top; }
td.num, th.num { text-align:right; font-variant-numeric:tabular-nums; }
td.best { color:var(--accent); font-weight:700; }
td.na { color:var(--muted); font-style:italic; text-align:center; }
.muted { color:var(--muted); font-size:7.8pt; }
.cols { display:grid; grid-template-columns:1fr 1fr; gap:24px; }
p + p { margin-top:5px; }
ul { padding-left:14px; }
li { margin-bottom:4px; }
.foot { position:absolute; left:.6in; right:.6in; bottom:.32in; display:flex; justify-content:space-between; border-top:1px solid var(--rule); padding-top:6px; }
.sets td:nth-child(1) { width:1.35in; }
.sets td { font-size:8.4pt; }
.callout { background:var(--accent-soft); border-left:2px solid var(--accent); padding:7px 10px; font-size:8.6pt; color:var(--ink-2); margin:4px 0 10px; }
"""


def top(right):
    return f'<div class="top"><div class="brand"><img src="{ICON}" alt="">AirCaps <em>AI</em></div><div class="eyebrow">{right}</div></div>'


def foot(n):
    return f'<div class="foot"><span class="eyebrow">aircaps.ai · Speech-to-text evaluation</span><span class="eyebrow">{n} / 3</span></div>'


HTML = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>AirCaps vs Speechmatics and NVIDIA Parakeet: conversational and code-switched speech</title><style>{CSS}</style></head><body>

<section class="page"><div class="glow"></div>
{top('<b>Evaluation</b> · December 2026')}
<h1>Fewer errors on accented,<br><em>mixed-language conversation.</em></h1>
<p class="lede">AirCaps A5S Async against Speechmatics and NVIDIA Parakeet on seven public test sets
covering accented English, recordings that switch between Mandarin, Spanish or French and
English, multi-speaker conversations and filler words. Same audio for every system, scored with the same open-source code.</p>
<div class="stats">
  <div class="stat"><b>7<small> of 7 sets</small></b><p>AirCaps has the lowest error rate on all seven sets, against both Speechmatics and Parakeet v3.</p></div>
  <div class="stat"><b>{min(cs)}–{max(cs)}%</b><p>fewer errors than Speechmatics on Mandarin, Spanish and French code-switching.</p></div>
  <div class="stat"><b>{sa['p50']:.1f} s<small> vs {ss['p50']:.1f} s</small></b><p>median time to a finished transcript for a 4–20 s clip, AirCaps vs Speechmatics.</p></div>
</div>
<h2>Error rate by test set</h2>
<div class="grid">
{''.join(panel(*s) for s in SETS)}
</div>
<p class="note">Code-switched sets: AirCaps was sent the recording's main language (<code>zh</code>, <code>es</code> or
<code>fr</code>); Speechmatics its bilingual Mandarin–English or Spanish–English pack, or French; Parakeet v3 detects the
language itself. Sent <code>en</code> instead, AirCaps scores 11.2 (ASCEND), 25.9 (Miami), 14.4 and 8.8 (CS-FLEURS fr, es):
still ahead of Speechmatics on ASCEND, Miami and CS-FLEURS fr, but behind on CS-FLEURS es: AirCaps 8.8 sent <code>en</code> against Speechmatics 8.1 (AirCaps 6.7 sent <code>es</code>).</p>
{foot(1)}
</section>

<section class="page">
{top('Results in full · test sets')}
<h2 style="margin-top:16px">All results <em>(% error, lower is better)</em></h2>
<table>
<tr><th>Test set</th><th>Metric</th>{''.join(f'<th class="num">{p}</th>' for p in PROVIDERS)}</tr>
{table_rows()}
</table>
<p class="muted">Best per row in violet. cpWER also scores who said each word; it needs speaker labels, which Parakeet does
not produce and the Miami transcripts do not carry. On single-speaker clips cpWER equals WER.</p>
<h2 style="margin-top:12px">The test sets</h2>
<table class="sets">
<tr><th>Test set</th><th>What it is</th><th>What it tests</th></tr>
<tr><td><b>DAI English</b><br><span class="muted">48 recordings · 2 h</span></td><td>Recordings of two people talking freely to each other, often talking over one another.</td><td>Whether every word is caught when people interrupt and overlap, and whether each word goes to the right speaker.</td></tr>
<tr><td><b>Monsoon en-IN</b><br><span class="muted">2,102 clips · 5.6 h</span></td><td>Short clips (1–15 s) of people in India speaking English naturally, as on a phone or video call.</td><td>Accented English, and whether the "uh"s and "um"s people really say are kept in the transcript.</td></tr>
<tr><td><b>EdAcc</b><br><span class="muted">9,289 clips · 16.9 h</span></td><td>Pairs of people talking freely over video calls, with first and second language speakers of English from around the world (University of Edinburgh).</td><td>Conversational English across 24 accent groups, from Nigerian, Kenyan and Indian English to Vietnamese and Spanish speakers.</td></tr>
<tr><td><b>ASCEND</b><br><span class="muted">1,315 clips · 0.9 h</span></td><td>Students in Hong Kong chatting, moving between Mandarin and English, often inside one sentence.</td><td>A recording that starts in Mandarin and switches to English (or back), the case where a single locked language fails.</td></tr>
<tr><td><b>Bangor Miami</b><br><span class="muted">11 recordings · 5.6 h</span></td><td>Full-length conversations between bilingual friends and family in Miami, recorded at home, moving freely between Spanish and English.</td><td>Long, messy, real-life Spanish–English conversations sent as whole files, with background noise and casual speech.</td></tr>
<tr><td><b>CS-FLEURS fra-eng</b><br><span class="muted">307 clips · 0.8 h</span></td><td>People reading out sentences that mix French and English.</td><td>Switching between French and English on clean audio, so language handling is measured on its own.</td></tr>
<tr><td><b>CS-FLEURS spa-eng</b><br><span class="muted">320 clips · 1.0 h</span></td><td>The same, for sentences that mix Spanish and English.</td><td>Switching between Spanish and English on clean audio.</td></tr>
</table>
<p class="muted">Sources and licences: DAI-ASR; Voice Arena Monsoon (its private split is one of the Open ASR Leaderboard's conversational test
sets); EdAcc (University of Edinburgh, CC BY-SA 4.0, full test split); ASCEND (HKUST); Bangor Miami (TalkBank, GPL-3; 11 of the 12 recordings in the public mirror); CS-FLEURS (CC BY-NC 4.0, used for evaluation only).</p>

{foot(2)}
</section>

<section class="page">
{top('Speed · fillers · method')}
<h2 style="margin-top:14px">Speed <em>(time to a finished transcript)</em></h2>
<table>
<tr><th>Audio</th><th class="num">Files</th><th class="num">AirCaps p50</th><th class="num">Speechmatics p50</th>
<th class="num">AirCaps p90</th><th class="num">Speechmatics p90</th><th class="num">AirCaps RTF</th><th class="num">Speechmatics RTF</th></tr>
{lat_rows()}
</table>
<p class="muted">One request at a time per provider, both run side by side from the same machine on 9 Dec 2026, same files in the
same order. Time runs from sending the file to having the whole transcript (upload, queue and polling included).
RTF = total processing time ÷ total audio duration (0.1 = ten times faster than real time).</p>

<div style="margin-top:6px">
<div>
<h2>Method</h2>
<ul>
<li><b>Whole files, one request each.</b> Clips and full conversations (up to 40 min) were sent as they are: nothing cut or stitched.</li>
<li><b>Systems.</b> AirCaps A5S Async v1 (production API); speaker labels off on the single-speaker clip sets (Monsoon, EdAcc, ASCEND, CS-FLEURS), on for DAI and Miami. Speechmatics batch API, Enhanced, speaker labels on. NVIDIA
Parakeet TDT 0.6B v3 (25 European languages), self-hosted with NVIDIA NeMo on one H100.
All run 9 Dec 2026.</li>
<li><b>Scoring.</b> Hugging Face Open ASR Leaderboard text normaliser. WER for single-speaker clips; MER for
Mandarin–English (Mandarin per character, English per word). Multi-speaker recordings use MeetEval: cpWER (who said
what), ORC-WER (words only, so systems without speaker labels compare fairly) and tcORC-WER for the long Miami
conversations (words matched within 5 s).</li>
<li><b>Open source.</b> Everything here (dataset preparation, provider adapters, scoring, speed test, and every provider's raw responses on the public sets) is at
github.com/aircaps/conversational-stt-eval, built on AirCaps' public A5S Async v1 benchmark harness.</li>
</ul>
</div>
</div>
<div class="cols" style="margin-top:14px">
<div>
<h3>Filler words (Monsoon en-IN, 1,437 in the references)</h3>
<table>
<tr><th>System</th><th class="num">Recall %</th><th class="num">Precision %</th></tr>
{filler_rows()}
</table>
<p class="muted">Recall: share of the reference's uh / um / ah / hmm the system wrote. Precision: share of the fillers it wrote that
are in the reference. AirCaps and Parakeet v3 both keep over 90%; AirCaps adds fewer that the human transcriber left out.
Speechmatics drops almost 3 in 10.</p>
</div>
<div>
<h3>How the differences hold up</h3>
<p>Paired bootstrap over recordings (2,000 resamples), 95% interval of the AirCaps vs Speechmatics gap in points:</p>
<table>
<tr><th>Set</th><th class="num">Gap</th><th class="num">95% interval</th></tr>
<tr><td>DAI English (cpWER)</td><td class="num">8.9</td><td class="num">8.0 – 10.1</td></tr>
<tr><td>Monsoon en-IN</td><td class="num">1.0</td><td class="num">0.8 – 1.2</td></tr>
<tr><td>EdAcc</td><td class="num">2.9</td><td class="num">2.7 – 3.1</td></tr>
<tr><td>ASCEND (AirCaps sent <code>en</code>)</td><td class="num">5.5</td><td class="num">4.7 – 6.4</td></tr>
<tr><td>CS-FLEURS fr-en</td><td class="num">5.2</td><td class="num">3.9 – 6.5</td></tr>
<tr><td>CS-FLEURS es-en</td><td class="num">1.4</td><td class="num">0.7 – 2.1</td></tr>
</table>
<p class="muted">No interval includes zero.</p>
</div>
</div>

{foot(3)}
</section>
</body></html>"""

OUT.write_text(HTML)
print("wrote", OUT)
