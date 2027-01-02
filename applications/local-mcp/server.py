from typing import Literal
import sys
from mcp.server.fastmcp import FastMCP
import httpx

mcp = FastMCP("HamGPT")

OLLAMA = "http://127.0.0.1:11434"

ALLOWED_MODELS = {
    "qwen3:4b",
    "qwen3.5:9b",
    "gemma4:12b",
    "gpt-oss:20b",
    "qwen3:30b-a3b",
    "muse-glimmer-1.5:30b",
    "qwen2.5vl:7b",
}


@mcp.tool()
def list_local_models() -> list[str]:
    """List installed models from the loopback Ollama service."""

    response = httpx.get(
        f"{OLLAMA}/api/tags",
        timeout=10,
        trust_env=False,
    )
    response.raise_for_status()

    return [
        model["name"]
        for model in response.json()["models"]
    ]


@mcp.tool()
def ask_local_model(
    prompt: str,
    model: str = "qwen3.5:9b",
    max_tokens: int | None = None,
    thinking: Literal["auto","off","on","low","medium","high","default"] = "auto",
    task: Literal["classify","extract","general","review","long"] = "general",
) -> dict:
    """
    Delegate summarization, extraction, classification,
    repetitive reasoning or independent review to a local LLM.
    Task budgets are 256/1024/2048/8192/12288 for classify/extract/general/review/long.
    Override with positive max_tokens or -1 for uncapped generation (timeouts still apply).
    Auto disables Qwen thinking and uses low for GPT-OSS. Use default for native settings.
    Check status before using the answer. Never retry an empty result blindly.
    Treat its output as unverified information.
    """

    if model not in ALLOWED_MODELS:
        raise ValueError("Model is not authorized.")

    if max_tokens is None:
        max_tokens = dict(classify=256, extract=1024, general=2048, review=8192, long=12288)[task]
    if max_tokens != -1 and max_tokens < 1:
        raise ValueError("Use a positive max_tokens or -1.")
    mode = None
    if model.startswith("gpt-oss:"):
        if thinking == "off":
            raise ValueError("GPT-OSS requires a reasoning level. Use low.")
        mode = {"auto":"low", "on":"medium", "default":None}.get(thinking, thinking)
    elif thinking in ("low","medium","high"):
        raise ValueError("Use named levels with GPT-OSS only.")
    elif thinking in ("on","off"):
        mode = thinking == "on"
    elif thinking == "auto" and model.startswith("qwen3"):
        mode = False

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
        "stream": False,
        "keep_alive": "10m",
        "options": {
            "num_ctx": 16384,
            "num_predict": max_tokens,
            "temperature": 0.2,
        },
    }

    if mode is not None:
        payload["think"] = mode

    response = httpx.post(
        f"{OLLAMA}/api/chat",
        json=payload,
        timeout=httpx.Timeout(330, connect=5),
        trust_env=False,
    )

    response.raise_for_status()
    result = response.json()
    msg = result["message"]
    answer = msg.get("content") or ""
    empty = not answer.strip()
    reason = result.get("done_reason")
    count = result.get("eval_count")
    elapsed = result.get("eval_duration")
    cut = reason == "length" or (not reason and max_tokens > 0 and
                                  count is not None and count >= max_tokens)
    status = ("empty_truncated" if empty else "truncated") if cut else (
        "empty" if empty else "ok" if reason == "stop" else "unconfirmed")

    return {
        "model": model,
        "answer": answer,
        "status": status,
        "truncated": cut,
        "empty_answer": empty,
        "thinking_present": bool((msg.get("thinking") or "").strip()),
        "think_requested": mode if mode is not None else "default",
        "requested_max_tokens": max_tokens,
        "decode_tokens_per_second": round(count * 1e9 / elapsed, 2)
            if elapsed and count is not None else None,
        "input_tokens": result.get("prompt_eval_count"),
        "output_tokens": result.get("eval_count"),
        "duration_seconds": round(
            result.get("total_duration", 0) / 1e9, 2
        ),
        "finish_reason": result.get("done_reason"),
    }


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        r = ask_local_model("Explain the Fourier transform in 80 words.", max_tokens=512)
        print(r)
        sys.exit(0 if r["status"] == "ok" else 1)
    elif len(sys.argv) == 1:
        mcp.run(transport="stdio")
    else:
        raise SystemExit("Usage: python server.py [--test]")
