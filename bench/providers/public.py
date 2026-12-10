"""Remove hosted-job metadata before saving responses for publication."""


def public_response(provider: str, response: dict) -> dict:
    if provider in ("aircaps", "aircaps_nolabels"):
        omit = {"id", "file_id", "audio_url", "metadata", "webhook_url", "webhook_status",
                "webhook_status_code", "error"}
        return {k: v for k, v in response.items() if k not in omit}
    if provider == "speechmatics":
        return {k: v for k, v in response.items() if k != "job"}
    return response
