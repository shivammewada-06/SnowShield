import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

_CACHED_MODELS = None


def get_working_models(client: genai.Client) -> list[str]:
    global _CACHED_MODELS
    if _CACHED_MODELS:
        return _CACHED_MODELS

    available = []
    for m in client.models.list():
        name = m.name.replace("models/", "")
        actions = getattr(m, "supported_actions", []) or []
        if "flash" in name.lower() and "generateContent" in actions:
            available.append(name)

    available.sort(key=lambda x: ("lite" not in x, x))
    _CACHED_MODELS = available or ["gemini-3.8-flash"]
    return _CACHED_MODELS


def generate_text(prompt: str, timeout_ms: int = 45000) -> str:
    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY"),
        http_options=types.HttpOptions(
            timeout=timeout_ms,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )

    models = get_working_models(client)
    last_err = None

    for model_name in models:
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            return resp.text
        except Exception as err:
            last_err = err
            err_str = f"{type(err).__name__}: {err}"
            if any(code in err_str for code in ("503", "504", "429", "404", "400", "UNAVAILABLE", "DEADLINE_EXCEEDED", "ReadTimeout", "timed out")):
                continue
            raise err
    raise last_err