"""Adaptive coding generation using approved reports, then the supplied syllabus."""

import json
import logging
import re
import secrets
from collections import Counter
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from .coach import generate, normalized_name, matching_roles
from .db import Experience
from .interview_duplicates import repeated_question

SYLLABUS = json.loads(Path(__file__).with_name("coding_syllabus.json").read_text(encoding="utf-8"))
LEVELS = ["easy", "medium", "hard"]
HEADINGS = ["Task", "Function signature", "Constraints", "Example 1", "Example 2", "Complexity requirement"]
log = logging.getLogger(__name__)


def syllabus_plan(prior_questions):
    """Prefer unused concepts and select a different section for every retry."""
    section_counts = Counter(q.get("topic") for q in prior_questions)
    topic_counts = Counter(q.get("subtopic") for q in prior_questions)
    options = [(section, topic) for section, topics in SYLLABUS.items() for topic in topics]
    secrets.SystemRandom().shuffle(options)
    options.sort(key=lambda item: (topic_counts[item[1]], section_counts[item[0]]))
    plan = []
    for section, topic in options:
        if section not in {item[0] for item in plan}:
            plan.append((section, topic))
        if len(plan) == 3:
            return plan


def syllabus_labels(section, topic):
    for name, topics in SYLLABUS.items():
        if normalized_name(name) == normalized_name(section):
            for value in topics:
                if normalized_name(value) == normalized_name(topic):
                    return name, value
    return None


def format_question(prompt):
    """Accept inline/Markdown headings without rewriting embedded code."""
    chunks = re.split(r"(```[\s\S]*?(?:```|$)|`[^`\n]+`)", prompt.replace("\r\n", "\n"))
    pattern = r"(?<!\w)(?:\*\*)?(" + "|".join(re.escape(h) for h in HEADINGS) + r")(?:\*\*)?\s*:(?:\*\*)?"
    labels = {heading.casefold(): heading for heading in HEADINGS}
    for index, chunk in enumerate(chunks):
        if chunk.startswith('`'):
            continue
        chunks[index] = re.sub(pattern, lambda match: "\n\n" + labels[match.group(1).casefold()] + ":\n", chunk, flags=re.I)
    return "".join(chunks).strip()


def next_difficulty(current, score):
    step = 1 if score >= 80 else -1 if score < 50 else 0
    return LEVELS[max(0, min(2, LEVELS.index(current) + step))]


def complete_sections(prompt):
    """Require one nonempty section per heading; code literals are not headings."""
    visible = re.sub(r"```[\s\S]*?(?:```|$)", lambda match: "CODE" + "\n" * match[0].count("\n"), prompt)
    pattern = r"(?im)^\s*(" + "|".join(re.escape(h) for h in HEADINGS) + r")\s*:"
    matches = list(re.finditer(pattern, visible))
    if [match[1].casefold() for match in matches] != [heading.casefold() for heading in HEADINGS]:
        return False
    return all(visible[match.end():matches[index + 1].start() if index + 1 < len(matches) else len(visible)].strip()
               for index, match in enumerate(matches))


class CodingQuestion(BaseModel):
    topic: str = Field(min_length=1, max_length=100)
    subtopic: str = Field(min_length=1, max_length=150)
    prompt: str = Field(min_length=20, max_length=12000)
    source_id: str | None = None
    source_question_index: int | None = Field(default=None, ge=0)


def senior_questions(db, target):
    reports = db.scalars(select(Experience).where(Experience.status == "approved").order_by(Experience.id)).all()
    reports = [report for report in reports if normalized_name(report.company) == normalized_name(target["company"])]
    eligible = matching_roles(target["company"], target["role"], tuple(sorted({r.role for r in reports}))) if reports else ()
    candidates = []
    for report in reports:
        if normalized_name(report.company) != normalized_name(target["company"]):
            continue
        if report.role not in eligible:
            continue
        for index, prompt in enumerate(report.content.get("questions", [])):
            candidates.append({"id": report.id, "question_index": index, "question": prompt,
                               "title": report.content.get("title", "Senior interview experience"),
                               "topics": report.content.get("topics", []), "sample": report.sample})
    return candidates


def generate_question(db, target, language, difficulty, questions, results, prior):
    previous = list(dict.fromkeys(q["prompt"] for record in prior if record.data.get("kind") == "coding"
                                 for q in record.data.get("questions", [])))
    previous = list(dict.fromkeys(format_question(prompt) for prompt in previous + [q["prompt"] for q in questions]))
    prior_questions = [q for record in prior if record.data.get("kind") == "coding"
                       for q in record.data.get("questions", [])] + questions
    plan = syllabus_plan(prior_questions)
    used_sources = {(q.get("source", {}).get("id"), q.get("source", {}).get("question_index"))
                    for record in prior if record.data.get("kind") == "coding"
                    for q in record.data.get("questions", []) if q.get("source")}
    used_sources.update((q["source"]["id"], q["source"]["question_index"])
                        for q in questions if q.get("source"))
    candidates = [item for item in senior_questions(db, target)
                  if (item["id"], item["question_index"]) not in used_sources]
    # Bound provider context; the exclusion check itself uses all prior prompts.
    candidates = candidates[:100]
    history = [{"topic": q["topic"], "difficulty": q.get("difficulty"), "prompt": q["prompt"],
                "answer": results[q["id"]].get("submitted_answer", ""),
                "score": results[q["id"]]["score"],
                "improvements": results[q["id"]].get("improvements", [])}
               for q in questions if q["id"] in results][-5:]
    rejected = []
    validation_feedback = []

    def reject(result, reason):
        rejected.append(result["prompt"])
        validation_feedback.append(reason)
        log.info("Coding generation rejected: %s", reason)

    for attempt in range(3):
        requested_section, requested_subtopic = plan[attempt]
        def demo():
            topics = [(section, topic) for section, topics in SYLLABUS.items() for topic in topics]
            position = len(previous) + attempt
            section, topic = topics[position % len(topics)]
            return dict(topic=section, subtopic=topic,
                        prompt=f"Task:\nImplement {topic}.\n\nFunction signature:\nUse {language} for your implementation.\n\nConstraints:\nExplain valid inputs and boundary cases.\n\nExample 1:\nDescribe a normal-case dry run.\n\nExample 2:\nDescribe an edge-case dry run.\n\nComplexity requirement:\nAnalyze time and auxiliary space.\nDemo practice prompt at {difficulty} difficulty.",
                        source_id=None, source_question_index=None)

        result = generate(CodingQuestion,
            "Generate exactly one self-contained coding problem in the selected programming language and requested difficulty. "
            "Use the student's previous answers, scores and improvements to phrase a suitable next problem. "
            "Prefer a relevant coding question from supplied approved senior_candidates. Preserve its original algorithmic "
            "concept while adapting wording, examples, function signature and constraints to language and difficulty. "
            "Do not treat behavioral, HR or general discussion questions as coding questions. Set source_id and "
            "source_question_index exactly to the selected candidate's identifiers. If no relevant unused coding question "
            "is available, generate your own problem ONLY from requested_topic in syllabus; use its section as topic and its "
            "subtopic from that section, with both source fields null. Never fabricate provenance or employer claims. "
            "Do not repeat or paraphrase excluded_questions or rejected_questions; changing numbers alone is not fresh. "
            "Choose another concept when a senior question would repeat a previous task. "
            "Use these exact headings on separate lines: Task:, Function signature:, Constraints:, Example 1:, "
            "Example 2:, Complexity requirement:. Include concrete Input:, Output:, and Explanation: in examples. "
            "Use the selected language's types and terminology; do not default to Python. "
            "Keep complexity and constraints achievable for the requested difficulty. Do not give the solution.",
            {"target": target, "language": language, "difficulty": difficulty, "history": history,
             "senior_candidates": candidates,
             "generation_mode": "senior_preferred" if candidates else "syllabus_only",
             "requested_topic": {"section": requested_section, "subtopic": requested_subtopic},
             "syllabus": SYLLABUS if candidates else {requested_section: [requested_subtopic]},
             "excluded_questions": previous[-150:], "rejected_questions": rejected,
             "validation_feedback": validation_feedback, "attempt": attempt}, demo)
        result["prompt"] = format_question(result["prompt"])
        source = None
        if result["source_id"] is not None:
            match = next((item for item in candidates if item["id"] == result["source_id"]
                          and item["question_index"] == result["source_question_index"]), None)
            if match is None:
                reject(result, "Invalid senior source; select a supplied source or use the requested syllabus topic with null source fields.")
                continue
            source = {"id": match["id"], "question_index": match["question_index"], "title": match["title"],
                      "reported_question": match["question"], "sample": match["sample"]}
        else:
            labels = syllabus_labels(result["topic"], result["subtopic"])
            if result["source_question_index"] is not None or labels is None:
                reject(result, "Invalid syllabus labels; copy requested_topic section/subtopic exactly and use null source fields.")
                continue
            result["topic"], result["subtopic"] = labels
        if repeated_question(result["prompt"], previous + rejected):
            reject(result, "Repeated task; solve a different concept using the new requested_topic, not renamed values or rephrased wording.")
            continue
        if not complete_sections(result["prompt"]):
            reject(result, "Incomplete coding sections; include all six requested headings once, in order, with nonempty content.")
            continue
        return {"id": uuid4().hex, "topic": result["topic"], "subtopic": result["subtopic"],
                "prompt": result["prompt"], "choices": [], "difficulty": difficulty,
                "origin": "senior" if source else "syllabus", "source": source}
    raise HTTPException(503, "Could not generate a fresh coding question. Your saved progress remains unchanged. Please retry.")
