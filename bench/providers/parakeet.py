"""NVIDIA Parakeet TDT 0.6B v3 (nvidia/parakeet-tdt-0.6b-v3), self-run with NeMo on one GPU (eval/parakeet/).
No API: the stored response is the model's text and word timestamps (eval/parakeet/import_parakeet.py writes it in
the bench's raw format). The model detects the language itself. No diarization: one speaker label."""
from .base import Provider, Word


class ParakeetV3(Provider):
    name = "parakeet_v3"

    def words(self, response):
        return [Word("speaker", w["start"], w["end"], w["word"]) for w in response.get("words") or []]
