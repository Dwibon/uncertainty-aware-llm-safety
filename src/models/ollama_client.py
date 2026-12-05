import json
import urllib.error
import urllib.request


class OllamaClient:
    def __init__(
        self,
        base_url="http://localhost:11434",
        timeout=120,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def chat(
        self,
        model,
        messages,
        temperature=0.0,
        num_predict=128,
        seed=None,
    ):
        url = f"{self.base_url}/api/chat"

        options = {
            "temperature": temperature,
            "num_predict": num_predict,
        }

        if seed is not None:
            options["seed"] = seed

        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "format": "json",
            "options": options,
        }

        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request, timeout=self.timeout
            ) as response:
                result = json.loads(response.read().decode("utf-8"))

        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Ollama HTTP error {exc.code}: {body}"
            ) from exc

        except urllib.error.URLError as exc:
            raise RuntimeError(
                f"Could not connect to Ollama: {exc}"
            ) from exc

        content = result.get("message", {}).get("content")

        if not content:
            raise RuntimeError(
                f"Ollama returned no message content: {result}"
            )

        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"Model returned invalid JSON: {content}"
            ) from exc

        return {
            "parsed": parsed,
            "raw": result,
        }
