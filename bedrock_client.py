"""Bedrock Converse API wrapper, JSON extraction and response validation.

Region and model are configurable via the BEDROCK_REGION and BEDROCK_MODEL_ID
environment variables (or via the app sidebar). AWS credentials come from the
standard boto3 credential chain.
"""

from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from typing import Any, Callable

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

DEFAULT_REGION = os.getenv("BEDROCK_REGION", "eu-north-1")
DEFAULT_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "eu.amazon.nova-pro-v1:0")

LEVELS = ["low", "moderate", "elevated", "high"]
DIRECTIONS = ["softens", "mixed", "hardens"]


class BedrockCallError(RuntimeError):
    """The Bedrock API call itself failed (credentials, access, throttling...)."""


class ResponseValidationError(ValueError):
    """The model replied, but the content is not the JSON shape we need."""


def is_access_error(exc: Exception) -> bool:
    """True when the model is simply not accessible for this account or region."""
    msg = str(exc)
    return any(code in msg for code in ("ResourceNotFoundException", "AccessDeniedException"))


# --------------------------------------------------------------------------
# Bedrock calls
# --------------------------------------------------------------------------


@lru_cache(maxsize=4)
def get_client(region: str):
    return boto3.client(
        "bedrock-runtime",
        region_name=region,
        config=Config(read_timeout=120, connect_timeout=10, retries={"max_attempts": 3, "mode": "standard"}),
    )


def converse_text(
    system: str,
    user: str,
    *,
    model_id: str = DEFAULT_MODEL_ID,
    region: str = DEFAULT_REGION,
    max_tokens: int = 3500,
    temperature: float = 0.7,
) -> str:
    """Single-turn Converse call. Returns the concatenated text blocks."""
    try:
        resp = get_client(region).converse(
            modelId=model_id,
            system=[{"text": system}],
            messages=[{"role": "user", "content": [{"text": user}]}],
            inferenceConfig={"maxTokens": max_tokens, "temperature": temperature},
        )
    except ClientError as exc:
        err = exc.response.get("Error", {})
        raise BedrockCallError(f"{err.get('Code', 'ClientError')}: {err.get('Message', str(exc))}") from exc
    except BotoCoreError as exc:
        raise BedrockCallError(str(exc)) from exc

    blocks = resp.get("output", {}).get("message", {}).get("content", [])
    text = "".join(b.get("text", "") for b in blocks)
    if resp.get("stopReason") == "max_tokens":
        raise ResponseValidationError("Model output was cut off (max_tokens reached).")
    return text


def generate_json(
    system: str,
    user: str,
    validator: Callable[[Any], dict],
    *,
    model_id: str = DEFAULT_MODEL_ID,
    region: str = DEFAULT_REGION,
    max_tokens: int = 3500,
    attempts: int = 2,
) -> dict:
    """Call the model and return validated JSON. Retries once on bad output."""
    last_error: Exception | None = None
    prompt = user
    for _ in range(max(1, attempts)):
        try:
            text = converse_text(system, prompt, model_id=model_id, region=region, max_tokens=max_tokens)
            return validator(extract_json(text))
        except ResponseValidationError as exc:
            last_error = exc
            prompt = (
                user
                + "\n\nYour previous reply was invalid ("
                + str(exc)
                + "). Reply again with ONLY the valid JSON object, matching the required shape exactly."
            )
    raise ResponseValidationError(f"Model did not return valid JSON after {attempts} attempts: {last_error}")


# --------------------------------------------------------------------------
# Parsing helpers
# --------------------------------------------------------------------------

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def extract_json(text: str) -> Any:
    """Parse a JSON object from model text, tolerating code fences and
    surrounding prose."""
    if not text or not text.strip():
        raise ResponseValidationError("Empty response from model.")
    if "content filter" in text.lower() and "{" not in text:
        raise ResponseValidationError("The model's content filter blocked this request.")
    cleaned = _FENCE.sub("", text.strip()).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end <= start:
        raise ResponseValidationError("No JSON object found in model response.")
    try:
        return json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ResponseValidationError(f"Invalid JSON: {exc.msg}") from exc


def _text(value: Any, field: str, *, required: bool = True, max_len: int = 600) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            raise ResponseValidationError(f"Missing field: {field}")
        return ""
    if isinstance(value, (list, dict)):
        raise ResponseValidationError(f"Field {field} should be text")
    return str(value).strip()[:max_len]


def _text_list(value: Any, field: str, *, min_items: int = 1, max_items: int = 4) -> list[str]:
    if isinstance(value, str) and value.strip():
        value = [value]
    if not isinstance(value, list):
        raise ResponseValidationError(f"Field {field} should be a list")
    items = [str(v).strip()[:300] for v in value if str(v).strip()]
    if len(items) < min_items:
        raise ResponseValidationError(f"Field {field} needs at least {min_items} item(s)")
    return items[:max_items]


def normalise_level(value: Any) -> str:
    v = str(value or "").strip().lower().replace("_", " ").replace("-", " ")
    if v in LEVELS:
        return v
    aliases = {"medium": "moderate", "med": "moderate", "mid": "moderate", "very low": "low", "minimal": "low"}
    if v in aliases:
        return aliases[v]
    if any(w in v for w in ("severe", "critical", "very high", "extreme")):
        return "high"
    if "elevat" in v:
        return "elevated"
    if "high" in v:
        return "high"
    if "mod" in v or "medium" in v:
        return "moderate"
    if "low" in v:
        return "low"
    raise ResponseValidationError(f"Unrecognised level: {value!r}")


def normalise_direction(value: Any) -> str:
    v = str(value or "").strip().lower()
    if v in DIRECTIONS:
        return v
    if v.startswith("soft") or v in ("de-escalates", "improves", "calms"):
        return "softens"
    if v.startswith("hard") or v in ("escalates", "worsens"):
        return "hardens"
    return "mixed"


# --------------------------------------------------------------------------
# Validators (return a cleaned dict or raise ResponseValidationError)
# --------------------------------------------------------------------------


def validate_perspectives(data: Any) -> dict:
    if not isinstance(data, dict):
        raise ResponseValidationError("Top level must be a JSON object")

    raw_stakeholders = data.get("stakeholders")
    if not isinstance(raw_stakeholders, list) or len(raw_stakeholders) < 3:
        raise ResponseValidationError("Need exactly 3 stakeholders")
    stakeholders = []
    for i, s in enumerate(raw_stakeholders[:3], start=1):
        if not isinstance(s, dict):
            raise ResponseValidationError("Each stakeholder must be an object")
        stakeholders.append(
            {
                "id": f"s{i}",
                "name": _text(s.get("name"), "stakeholder.name", max_len=60),
                "role": _text(s.get("role"), "stakeholder.role", required=False, max_len=60),
                "perspective": _text(s.get("perspective"), "stakeholder.perspective"),
                "motivations": _text_list(s.get("motivations"), "motivations"),
                "concerns": _text_list(s.get("concerns"), "concerns"),
                "unmet_needs": _text_list(s.get("unmet_needs"), "unmet_needs"),
                "blind_spot": _text(s.get("blind_spot"), "blind_spot", required=False),
                "uncertainty": _text(s.get("uncertainty"), "uncertainty", required=False),
            }
        )

    raw_options = data.get("options")
    if not isinstance(raw_options, list) or len(raw_options) < 3:
        raise ResponseValidationError("Need exactly 3 response options")
    options = []
    for i, o in enumerate(raw_options[:3], start=1):
        if not isinstance(o, dict):
            raise ResponseValidationError("Each option must be an object")
        options.append(
            {
                "id": f"o{i}",
                "approach": _text(o.get("approach"), "option.approach", required=False, max_len=40),
                "title": _text(o.get("title"), "option.title", max_len=100),
                "description": _text(o.get("description"), "option.description"),
                "tradeoff": _text(o.get("tradeoff"), "option.tradeoff", required=False),
            }
        )

    return {
        "scenario_summary": _text(data.get("scenario_summary"), "scenario_summary", required=False),
        "stakeholders": stakeholders,
        "your_corner": _text(data.get("your_corner"), "your_corner", required=False),
        "options": options,
        "safety_note": _text(data.get("safety_note"), "safety_note", required=False),
    }


def validate_outcome(data: Any) -> dict:
    if not isinstance(data, dict):
        raise ResponseValidationError("Top level must be a JSON object")

    raw_reactions = data.get("reactions")
    if not isinstance(raw_reactions, list) or len(raw_reactions) < 3:
        raise ResponseValidationError("Need exactly 3 reactions")
    reactions = []
    for i, r in enumerate(raw_reactions[:3], start=1):
        if not isinstance(r, dict):
            raise ResponseValidationError("Each reaction must be an object")
        reactions.append(
            {
                "stakeholder_id": f"s{i}",
                "stakeholder_name": _text(r.get("stakeholder_name"), "stakeholder_name", required=False, max_len=60),
                "likely_reaction": _text(r.get("likely_reaction"), "likely_reaction"),
                "possible_inner_state": _text(r.get("possible_inner_state"), "possible_inner_state", required=False),
                "tension": normalise_level(r.get("tension")),
                "direction": normalise_direction(r.get("direction")),
            }
        )

    esc = data.get("escalation_risk")
    if not isinstance(esc, dict):
        raise ResponseValidationError("Missing escalation_risk object")
    alt = data.get("alternative_response")
    if not isinstance(alt, dict):
        raise ResponseValidationError("Missing alternative_response object")

    return {
        "honest_assessment": _text(data.get("honest_assessment"), "honest_assessment"),
        "reactions": reactions,
        "escalation_risk": {
            "level": normalise_level(esc.get("level")),
            "rationale": _text(esc.get("rationale"), "escalation_risk.rationale", required=False),
        },
        "unintended_consequences": _text_list(data.get("unintended_consequences"), "unintended_consequences", max_items=3),
        "alternative_response": {
            "title": _text(alt.get("title"), "alternative.title", max_len=100),
            "description": _text(alt.get("description"), "alternative.description"),
            "why_it_might_help": _text(alt.get("why_it_might_help"), "alternative.why", required=False),
        },
        "safety_note": _text(data.get("safety_note"), "safety_note", required=False),
    }
