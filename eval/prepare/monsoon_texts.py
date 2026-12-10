"""Fetch the Monsoon en-IN public split's reference texts (column `text`) through the Hugging Face datasets-server
rows API, into sources/monsoon_texts.json ({id: text})."""
import json, time, urllib.request
rows, off = {}, 0
while True:
    u = ("https://datasets-server.huggingface.co/rows?dataset=VoiceArena/MonsoonASR-Open-ASR-leaderboard-en-IN"
         f"&config=default&split=test&offset={off}&length=100")
    for attempt in range(5):
        try:
            d = json.load(urllib.request.urlopen(u, timeout=60)); break
        except Exception:
            time.sleep(3)
    for r in d["rows"]:
        rows[r["row"]["id"]] = r["row"]["text"]
    off += 100
    if off >= d["num_rows_total"]:
        break
json.dump(rows, open("sources/monsoon_texts.json", "w"))
print(len(rows), "texts")
