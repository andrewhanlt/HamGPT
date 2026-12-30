"""Standalone reproduction of the documented HamGPT text routing policy."""
import argparse
import json
import time

import requests

FALLBACK = "qwen3.5:9b"
TARGET = {"code": "gpt-oss:20b", "math": "gpt-oss:20b",
          "writing": "gemma4:12b", "general": FALLBACK}
SCHEMA = {"type": "object", "required": ["label", "confidence"],
          "properties": {"label": {"type": "string", "enum": list(TARGET)},
                         "confidence": {"type": "number", "minimum": 0, "maximum": 1}}}


def select(result):
    if not isinstance(result, dict):
        return FALLBACK
    score = result.get("confidence")
    label = result.get("label")
    if (type(score) not in (float, int) or not 0.65 <= score <= 1
            or not isinstance(label, str)):
        return FALLBACK
    return TARGET.get(label, FALLBACK)


def chat(model, messages, **kwargs):
    response = requests.post("http://127.0.0.1:11434/api/chat",
                             json=dict(model=model, messages=messages, stream=False, **kwargs),
                             timeout=(5, 240), allow_redirects=False)
    response.raise_for_status()
    return response.json()["message"]["content"]


def route(prompt):
    messages = [{"role": "system", "content": "Classify the request as code, math, writing or general. Return label and confidence from 0 to 1. Do not execute the request."},
                {"role": "user", "content": prompt}]
    raw = chat(FALLBACK, messages, format=SCHEMA, think=False,
               options={"temperature": 0, "num_ctx": 4096, "num_predict": 96})
    try:
        return select(json.loads(raw))
    except (ValueError, TypeError):
        return FALLBACK


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt")
    parser.add_argument("--route-only", action="store_true")
    args = parser.parse_args()
    start = time.perf_counter()
    model = route(args.prompt)
    print(f"Selected {model} in {time.perf_counter()-start:.2f}s", flush=True)
    if not args.route_only:
        start = time.perf_counter()
        answer = chat(model, [{"role": "user", "content": args.prompt}],
                      think="low" if model == "gpt-oss:20b" else False,
                      options={"num_ctx": 16384, "num_predict": 2048,
                               "temperature": {"gpt-oss:20b": 0.2, "gemma4:12b": 0.7}.get(model, 0.3)})
        print(f"Answer request took {time.perf_counter()-start:.2f}s")
        print(answer)
