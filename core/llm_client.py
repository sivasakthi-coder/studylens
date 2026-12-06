"""One place that talks to the Groq LLM, so the rest of the code stays simple."""
import json
import re
import time

from core import config


class LLMError(Exception):
    """A friendly error message that can be shown directly to the student."""


def load_prompt(name):
    return (config.PROMPTS_DIR / f"{name}.txt").read_text(encoding="utf-8")


def get_client():
    if not config.GROQ_API_KEY:
        raise LLMError(
            "GROQ_API_KEY is missing. Create a free key at console.groq.com and put it in the .env file."
        )
    from groq import Groq

    return Groq(api_key=config.GROQ_API_KEY)


def chat_messages(messages, temperature=0.2, max_tokens=1800, retries=3):
    client = get_client()
    wait = 6
    for attempt in range(retries):
        try:
            reply = client.chat.completions.create(
                model=config.GROQ_MODEL,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                reasoning_effort="low",
            )
            return (reply.choices[0].message.content or "").strip()
        except Exception as error:  # the Groq SDK raises several error types
            text = str(error).lower()
            busy = any(k in text for k in ("429", "rate", "timeout", "overloaded", "503"))
            if busy and attempt < retries - 1:
                time.sleep(wait)
                wait *= 2
                continue
            if "429" in text or "rate" in text:
                raise LLMError("Groq free limit reached. Wait 1-2 minutes and try again.")
            if "401" in text or "invalid api key" in text:
                raise LLMError("Groq API key is wrong. Check GROQ_API_KEY in the .env file.")
            if "decommission" in text or "not found" in text or "does not exist" in text:
                raise LLMError(
                    "The Groq model name has changed. Open console.groq.com -> Models and set GROQ_MODEL in .env."
                )
            raise LLMError(f"Groq error: {error}")


def chat(system, user, temperature=0.2, max_tokens=1800):
    return chat_messages(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=temperature,
        max_tokens=max_tokens,
    )


def language_instruction(language):
    """language: 'English', 'Tamil' or 'Both'."""
    if language == "Tamil":
        return "Write in Tamil (தமிழ்). Keep technical terms in English letters."
    if language == "Both":
        return (
            "Write every point in English first, then its Tamil translation (தமிழ்) on the next line. "
            "Keep technical terms in English letters."
        )
    return "Write in simple English."


def extract_json(text):
    """Pull the first JSON array/object out of an LLM reply (handles ``` fences)."""
    cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    starts = [i for i in (cleaned.find("["), cleaned.find("{")) if i != -1]
    if not starts:
        raise ValueError("No JSON found in the reply")
    start = min(starts)
    end = max(cleaned.rfind("]"), cleaned.rfind("}"))
    return json.loads(cleaned[start : end + 1])