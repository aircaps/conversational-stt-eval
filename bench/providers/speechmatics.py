"""Speechmatics batch API (https://docs.speechmatics.com/api-ref/batch/create-a-new-job).

POST /v2/jobs with the audio and a transcription config, poll GET /v2/jobs/{id} until done, then fetch
/v2/jobs/{id}/transcript?format=json-v2. Punctuation comes back as separate items; it is joined to the word
before it, as the transcript text shows it.
"""
import asyncio
import json

from .base import Provider, Word, send

BASE = "https://asr.api.speechmatics.com/v2"


class Speechmatics(Provider):
    name = "speechmatics"

    def language_param(self, language: str) -> dict:
        return {"language": language}

    def request(self, language: str, dataset: str) -> dict:
        # Code-switched sets: Speechmatics' bilingual pack (settings: language_by_dataset)
        # Code-switched sets: Speechmatics' bilingual setting (settings: language_by_dataset), a language code or
        # a dict of config fields, e.g. {"language": "es", "domain": "bilingual-en"}
        over = (self.settings.get("language_by_dataset") or {}).get(dataset, language)
        if isinstance(over, dict):
            return {**super().request(over["language"], dataset), **over}
        return super().request(over, dataset)

    async def transcribe(self, client, audio, language, dataset):
        auth = {"Authorization": f"Bearer {self.key}"}
        config = {"type": "transcription",
                  "transcription_config": {"operating_point": self.model, **self.request(language, dataset)}}
        job = (await send(client, "POST", f"{BASE}/jobs", headers=auth, upload=audio, upload_field="data_file",
                          data={"config": json.dumps(config)})).json()
        jid = job["id"]
        while True:
            status = (await send(client, "GET", f"{BASE}/jobs/{jid}", headers=auth)).json()["job"]["status"]
            if status == "done":
                break
            if status in ("rejected", "deleted", "expired"):
                raise RuntimeError(f"job {jid} {status}")
            await asyncio.sleep(2)
        return (await send(client, "GET", f"{BASE}/jobs/{jid}/transcript", headers=auth,
                           params={"format": "json-v2"})).json()

    def words(self, response):
        out = []
        for item in response.get("results") or []:
            alt = (item.get("alternatives") or [{}])[0]
            text = alt.get("content", "")
            if item.get("type") == "punctuation" and out:
                out[-1].text += text
            elif item.get("type") == "word":
                out.append(Word(alt.get("speaker") or "unknown", item.get("start_time"), item.get("end_time"), text))
        return out
