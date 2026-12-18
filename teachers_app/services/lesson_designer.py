"""Designs unique lessons (outcomes, activities, resources, assessment) for sub-strands."""

import hashlib
import json
import os
import re
import time
from pathlib import Path

from teachers_app.ai_service import AIServiceError, generate_json_response

CACHE_FILE = Path(__file__).with_name("lesson_cache.json")
MIN_GAP = 13               # seconds between calls: the free tier allows 5 a minute
MAX_LESSONS_PER_CALL = 70  # a whole term (65 lessons at most) fits in one call
MAX_WAITS = 6              # how often to wait out a rate-limit or busy error
TEXT = ("knowledge", "skill", "attitude", "key_inquiry_question")
LISTS = ("experiences", "resources", "assessment")

LESSON = {
    "type": "object",
    "properties": {
        **{name: {"type": "string"} for name in TEXT},
        **{name: {"type": "array", "items": {"type": "string"}} for name in LISTS},
    },
    "required": [*TEXT, *LISTS],
}
SCHEMA = {
    "type": "object",
    "properties": {
        "sub_strands": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "lessons": {"type": "array", "items": LESSON},
                },
                "required": ["id", "lessons"],
            },
        }
    },
    "required": ["sub_strands"],
}

SYSTEM = (
    "You are an experienced Kenyan CBC junior school teacher breaking sub-strands "
    "into single lessons for a scheme of work. You receive several sub-strands. For "
    "each one return its id and exactly 'number_of_lessons' lessons, in teaching order, "
    "moving from introduction to practice, application and review. Each lesson covers "
    "a different, specific part of the sub-strand. "
    "For each lesson give: one knowledge, one skill and one attitude outcome (each "
    "starting with a verb, without 'the learner' or a letter label); 2 or 3 learning "
    "experiences; one key inquiry question; 2 to 4 learning resources specific to that "
    "lesson; 1 to 3 assessment methods. "
    "Knowledge is what the learner knows or understands (identify, state, describe, "
    "explain). Skill is what the learner does (use, work out, construct, write, "
    "perform). Attitude is what the learner values (appreciate, value, acknowledge, "
    "enjoy). No outcome may be repeated between the lessons of a sub-strand, and no "
    "lesson may repeat the outcomes listed in 'already_covered'. Stay within the "
    "outcomes, activities and resources supplied; do not add topics from other "
    "sub-strands or grades."
)


class DesignError(Exception):
    pass


_last_call = 0.0


def _clean(text):
    return str(text).strip().lower().rstrip(".")


def _valid(lessons, count, strict):
    if not isinstance(lessons, list) or len(lessons) != count:
        return False
    for lesson in lessons:
        if any(not str(lesson.get(f, "")).strip() for f in TEXT):
            return False
        if any(not [x for x in lesson.get(f, []) if str(x).strip()] for f in LISTS):
            return False
    kinds = ("knowledge", "skill", "attitude") if strict else ("knowledge", "skill")
    return all(len({_clean(l[k]) for l in lessons}) == count for k in kinds)


def _load_cache():
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_cache(cache):
    try:
        CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass  # a missing cache only costs extra AI calls


def _call(prompt, temperature):
    """One AI call, kept under the rate limit and retried while the service is busy."""
    global _last_call
    for _ in range(MAX_WAITS):
        time.sleep(max(0.0, _last_call + MIN_GAP - time.time()))
        _last_call = time.time()
        try:
            return generate_json_response(
                SYSTEM, prompt, SCHEMA, temperature=temperature,
                model=os.environ.get("GEMINI_DESIGN_MODEL") or None,
            )
        except AIServiceError as exc:
            message = str(exc)
            if not re.search(r"\b(429|503)\b|RESOURCE_EXHAUSTED|UNAVAILABLE", message):
                raise DesignError(f"The AI service stopped: {message}") from exc
            found = re.search(r"retry in ([\d.]+)s", message, re.I)
            time.sleep(float(found.group(1)) + 3 if found else 30)
    raise DesignError("The AI service is busy or over its limit. Try again in a few minutes.")


def _batches(pending):
    batch, size = [], 0
    for item in pending:
        count = item[0]["count"]
        if batch and size + count > MAX_LESSONS_PER_CALL:
            yield batch
            batch, size = [], 0
        batch.append(item)
        size += count
    if batch:
        yield batch


def _payload(job):
    return {
        "grade": job["grade"],
        "learning_area": job["area"],
        "strand": job["strand"],
        "sub_strand": job["title"],
        "number_of_lessons": job["count"],
        "curriculum_outcomes": job["outcomes"],
        "curriculum_activities": job["activities"],
        "curriculum_resources": job["resources"],
        "curriculum_assessment": job["assessment"],
        "already_covered": job["already_covered"],
    }


def design_lessons(jobs):
    """
    jobs: dicts with key, title, count and the sub-strand details.
    Returns {key: [lesson, ...]}. Finished sub-strands are remembered in a cache
    file, so a retry after a failure only asks for what is still missing.
    """
    cache, results, pending = _load_cache(), {}, []
    for job in jobs:
        body = _payload(job)
        digest = hashlib.sha1(json.dumps(body, sort_keys=True).encode()).hexdigest()
        saved = cache.get(digest)
        if _valid(saved, job["count"], strict=False):
            results[job["key"]] = saved
        else:
            pending.append((job, body, digest))

    for attempt in range(3):
        if not pending:
            break
        failed = []
        for batch in _batches(pending):
            prompt = json.dumps(
                {"sub_strands": [{"id": job["key"], **body} for job, body, _ in batch]},
                ensure_ascii=False,
            )
            answer = _call(prompt, temperature=0.3 + 0.2 * attempt).get("sub_strands") or []
            by_id = {item.get("id"): item.get("lessons") for item in answer}
            for job, body, digest in batch:
                lessons = by_id.get(job["key"])
                # The last attempt only insists that knowledge and skill differ
                if _valid(lessons, job["count"], strict=attempt < 2):
                    results[job["key"]] = cache[digest] = lessons
                else:
                    failed.append((job, body, digest))
            _save_cache(cache)
        pending = failed

    if pending:
        names = ", ".join(job["title"] for job, _, _ in pending[:3])
        raise DesignError(f"The AI could not make unique lessons for: {names}.")
    return results