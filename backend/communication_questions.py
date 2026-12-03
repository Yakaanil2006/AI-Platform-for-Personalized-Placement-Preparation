"""Scenario-led communication practice with a bounded, recent-history exclusion window."""
import re
import secrets
from uuid import uuid4

from fastapi import HTTPException


TOPICS = {
    "Professional email": (
        "Write an email applying for a {role} position at {company}. Connect your project experience to the role and request a conversation.",
        "Write an email to a recruiter asking to reschedule an interview because of an academic examination. Offer two alternative time slots.",
        "Write a project status email to your mentor. Explain what is complete, what remains, and one decision you need from them.",
        "Write a thank-you email after a technical interview for a {role} position. Refer to a project discussion and ask about the next steps.",
    ),
    "Self introduction": (
        "Introduce yourself to a campus interview panel for a {role} position. Connect your interests, project contribution, and learning goals.",
        "Introduce yourself to a new internship team. Explain your current skills, what you hope to learn, and how you can contribute.",
        "Introduce yourself to a recruiter from {company}. Explain why the {role} role interests you without making unsupported claims.",
        "Prepare a brief introduction for a project demonstration. State your responsibility and what the audience will learn.",
    ),
    "Project explanation": (
        "Explain the project to a non-technical classmate. Describe the problem, who benefits, and how a typical user interacts with it.",
        "Explain a design decision from the project to an interviewer for a {role} position. Describe an alternative and your reasoning.",
        "Summarize a project challenge for your faculty guide. Describe what you tried, what you learned, and the next experiment.",
        "Explain your individual project contribution to an interview panel. Separate your work from the team's work and describe how you checked it.",
    ),
    "Teamwork and conflict resolution": (
        "Two teammates disagree about which feature to prioritize. Write how you would acknowledge both views and help the team agree on a decision.",
        "A teammate has missed a milestone. Write a respectful message asking about blockers and agreeing on a realistic recovery plan.",
        "Your team has misunderstood a requirement. Write a message taking responsibility for clarifying it and proposing the next steps.",
        "A quiet teammate's suggestion was overlooked in a meeting. Explain how you would bring it back into the discussion constructively.",
    ),
    "Client communication": (
        "Explain a technical limitation to a non-technical project stakeholder. Describe its impact, an alternative, and the decision you need.",
        "A stakeholder requests a feature just before the demonstration. Write a response clarifying its value and negotiating scope without overpromising.",
        "A stakeholder reports a problem that you cannot yet reproduce. Write a response acknowledging the issue and requesting useful details.",
        "A planned project demonstration must be delayed. Write an update explaining the impact, what you are doing, and when you will follow up.",
    ),
    "Presentation and feedback": (
        "Write an opening for a project presentation. Introduce the user problem, your approach, and the structure of the demonstration.",
        "Write constructive feedback on a teammate's project presentation. Include one strength, one specific improvement, and a respectful suggestion.",
        "An interviewer asks a question you cannot answer confidently. Write how you would acknowledge the gap and explain your approach to finding out.",
        "Summarize the project for an internship handover. Explain the current state, outstanding work, and where the next person should begin.",
    ),
}
PROJECTS = (
    "a campus event registration portal", "a library lending service", "a student attendance app",
    "a local retailer's inventory tool", "a volunteer scheduling system", "a campus placement tracker",
    "a study group planner", "an appointment booking service", "a community feedback dashboard",
    "a personal budgeting app",
)
CONSTRAINTS = (
    "Use 100–140 words. Avoid jargon and keep a professional tone.",
    "Use 120–160 words. Include a clear opening and a specific next step.",
    "Use no more than 120 words. Be considerate and precise.",
    "Use 140–180 words. Support a claim with an example instead of inventing performance figures.",
    "Use 100–150 words. Keep sentences short and define any necessary technical term.",
    "Use 120–170 words. State what you know and avoid making unsupported promises.",
)
RECENT_LIMIT = 200


def fingerprint(prompt):
    return " ".join(re.findall(r"\w+", prompt.casefold()))


def practice_scenario(topic, target, used):
    """Select a genuinely specified exercise; never append random IDs to create novelty."""
    tasks = TOPICS[topic]
    capacity = len(tasks) * len(PROJECTS) * len(CONSTRAINTS)
    start = secrets.randbelow(capacity)
    for step in range(capacity):
        index = (start + step) % capacity
        constraint = CONSTRAINTS[index % len(CONSTRAINTS)]
        index //= len(CONSTRAINTS)
        project = PROJECTS[index % len(PROJECTS)]
        task = tasks[index // len(PROJECTS)].format(role=target["role"], company=target["company"])
        prompt = f"Practice scenario: You contributed to {project}.\n\n{task}\n\n{constraint}"
        if fingerprint(prompt) not in used:
            return {"topic": topic, "prompt": prompt, "choices": [], "correct": None, "explanation": ""}
    return None


def build_questions(count, target, prior, generate, schema):
    history = [q for test in prior if test.data["kind"] == "communication" for q in test.data["questions"]]
    recent = history[:RECENT_LIMIT]  # Records arrive newest first.
    used = {fingerprint(q["prompt"]) for q in recent}
    topics = tuple(TOPICS)
    offset = len(history) % len(topics)
    questions = []
    replacements = 0
    # One normal request per five questions plus at most two replacement requests.
    max_requests = (count + 4) // 5 + 2
    for attempt in range(max_requests):
        if len(questions) == count:
            break
        batch_count = min(5, count - len(questions))
        reserved = set(used)
        scenarios = []
        for index in range(batch_count):
            topic = topics[(offset + len(questions) + index + replacements) % len(topics)]
            scenario = practice_scenario(topic, target, reserved)
            if scenario is None:
                scenario = next((item for other in topics if (item := practice_scenario(other, target, reserved))), None)
            if scenario:
                reserved.add(fingerprint(scenario["prompt"]))
                scenarios.append(scenario)
        if len(scenarios) != batch_count:
            break
        try:
            batch = generate(schema,
                "Create exactly count distinct written communication questions, following the supplied scenarios in order. "
                "Keep each scenario's topic, audience, purpose, project context and response constraint. "
                "Do not return a sample answer. Use empty choices, null correct, and empty explanation. "
                "Avoid previous_prompts and previously generated questions. Make the situation meaningfully different; "
                "do not merely paraphrase an old question or append a random number. If replacing a duplicate, use "
                "the new scenario instead of repeating a common job-application email prompt.",
                {"kind": "communication", "count": batch_count,
                 "target": {"company": target["company"], "role": target["role"]},
                 "scenarios": scenarios,
                 "previous_prompts": [q["prompt"] for q in recent] + [q["prompt"] for q in questions]},
                lambda: {"questions": scenarios})
        except HTTPException as error:
            if error.status_code not in {429, 503}:
                raise
            break  # Validated practice-bank questions remain usable during provider outages.
        added = 0
        for index, question in enumerate(batch["questions"][:batch_count]):
            key = fingerprint(question["prompt"])
            if not key or key in used:
                continue
            used.add(key)
            questions.append({"id": uuid4().hex, "topic": scenarios[index]["topic"], "prompt": question["prompt"],
                              "choices": [], "correct": None, "explanation": ""})
            added += 1
        if not added and attempt > 0:
            break  # Repeated model output should not trap the student in a retry loop.
        if added < batch_count:
            replacements += 1
    while len(questions) < count:
        topic = topics[(offset + len(questions)) % len(topics)]
        scenario = practice_scenario(topic, target, used)
        # Every topic has 240 variants, more than the recent window. Allow another
        # topic defensively if a future bank edit makes a topic smaller.
        if scenario is None:
            scenario = next((item for topic in topics if (item := practice_scenario(topic, target, used))), None)
        if scenario is None:
            raise HTTPException(503, "Communication practice scenarios are unavailable. Please retry.")
        used.add(fingerprint(scenario["prompt"]))
        questions.append({"id": uuid4().hex, **scenario})
    return questions
