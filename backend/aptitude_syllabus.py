"""The user-supplied aptitude syllabus; concepts repeat, individual questions vary."""
import re
import secrets
from collections import Counter

SYLLABUS = {
    "Verbal Aptitude": {
        "Tenses": "Basic English verb tenses.",
        "Articles": "Definite and indefinite articles.",
        "Adjectives": "Adjectives and their correct usage.",
        "Prepositions": "Prepositions in context.",
        "Conjunctions": "Conjunctions and sentence connections.",
        "Subject-verb agreement": "Verb-noun/subject-verb agreement.",
        "Parts of speech": "Other basic English parts of speech.",
        "Vocabulary in context": "Word meanings in context.",
        "Idioms and phrases": "Idioms and phrases in context.",
        "Reading comprehension": "Read a supplied passage and infer or identify its meaning.",
        "Narrative sequencing": "Order events or sentences into a coherent narrative.",
    },
    "Quantitative Aptitude": {
        "Data interpretation: graphs": "Bar graphs, pie charts, and other graphs representing data.",
        "Data interpretation: 2D and 3D plots": "Interpret supplied coordinates or plotted data in two or three dimensions.",
        "Data interpretation: maps and tables": "Interpret supplied maps, scales, and tables.",
        "Numerical computation and estimation": "Numerical calculation and estimation.",
        "Ratios and percentages": "Ratios and percentages.",
        "Powers, exponents and logarithms": "Powers, exponents, and logarithms.",
        "Permutations and combinations": "Counting arrangements and selections.",
        "Series": "Numerical series.",
        "Mensuration and geometry": "Mensuration and geometry.",
        "Elementary statistics and probability": "Elementary statistics and probability.",
    },
    "Analytical Aptitude": {
        "Deduction and induction": "Deductive and inductive logic.",
        "Analogy": "Analogies.",
        "Numerical relations and reasoning": "Numerical relations and analytical reasoning.",
    },
}
# Expanded syllabus retains the earlier concepts alongside the requested additions.
SYLLABUS["Verbal Ability"] = SYLLABUS.pop("Verbal Aptitude")
SYLLABUS["Logical Reasoning"] = SYLLABUS.pop("Analytical Aptitude")
SYLLABUS["Quantitative Aptitude"].update({
    "Number System": "Divisibility rules, HCF and LCM, remainders, unit digits, prime numbers, factors and multiples.",
    "Simplification": "BODMAS, fractions, decimals, surds and indices.",
    "Percentages": "Percentage increase and decrease, successive percentages, percentage comparison.",
    "Profit and Loss": "Cost price, selling price, marked price, discount and successive discounts.",
    "Simple Interest": "Principal, rate, time and interest calculation.",
    "Compound Interest": "Annual and half-yearly compounding, depreciation.",
    "Ratio and Proportion": "Direct proportion, inverse proportion and compound ratio.",
    "Average": "Basic, weighted and combined averages.",
    "Mixtures and Alligation": "Mixture problems, replacement problems and concentration.",
    "Time and Work": "Individual and combined work, work efficiency, pipes and cisterns.",
    "Time, Speed and Distance": "Relative speed, trains, boats and streams, races.",
    "Problems on Ages": "Present, past and future ages.",
    "Partnership": "Investment and profit sharing.",
    "Permutation and Combination": "Arrangements, selections and circular permutations.",
    "Probability": "Coins, dice, cards and conditional probability.",
    "Sequence and Series": "Number series, arithmetic progressions and geometric progressions.",
    "Mensuration": "Area, perimeter, volume and surface area.",
    "Data Interpretation": "Tables, bar graphs, pie charts, line graphs and caselets.",
    "Logarithms": "Logarithmic rules and logarithmic equations.",
    "Algebra": "Linear equations, quadratic equations, inequalities and algebraic identities.",
})
SYLLABUS["Logical Reasoning"].update({
    "Number Series": "Find patterns and missing terms in number series.",
    "Alphabet Series": "Alphabet patterns and missing letters.",
    "Coding and Decoding": "Infer and apply letter, number or symbol coding rules.",
    "Blood Relations": "Infer family relationships from supplied statements.",
    "Direction Sense": "Directions, turns and displacement.",
    "Seating Arrangements": "Linear and circular arrangements with explicit constraints.",
    "Syllogisms": "Determine conclusions logically entailed by categorical premises.",
    "Classification (Odd One Out)": "Identify the item that differs under a stated or unambiguous rule.",
    "Ranking and Ordering": "Positions, ranks and relative ordering.",
    "Logical Puzzles": "Floor puzzles, box puzzles and scheduling puzzles.",
    "Statement and Assumptions": "Identify assumptions needed by a statement or argument.",
    "Statement and Conclusions": "Identify conclusions supported by supplied statements.",
    "Data Sufficiency": "Determine which supplied statements suffice to answer a question.",
    "Calendar Problems": "Dates, weekdays and leap years.",
    "Clock Problems": "Clock angles, times and relative hand positions.",
    "Venn Diagrams": "Set membership and overlaps from explicitly supplied data.",
    "Non-Verbal Reasoning": "Mirror images, water images, paper folding, figure completion and figure series. Supply a complete labeled text grid or coordinates for every figure; never require an absent image.",
})
SYLLABUS["Verbal Ability"].update({
    "Synonyms": "Identify equivalent word meanings in context.",
    "Antonyms": "Identify opposite word meanings in context.",
    "Vocabulary": "Word meaning and appropriate usage.",
    "Sentence Correction": "Correct grammar or usage while preserving meaning.",
    "Error Detection": "Identify grammatical errors in a supplied sentence.",
    "Fill in the Blanks": "Choose words that complete the supplied sentence correctly.",
    "Para Jumbles": "Reorder supplied sentences into a coherent paragraph.",
    "Sentence Completion": "Complete a sentence with a logically and grammatically suitable phrase.",
    "Active and Passive Voice": "Transform between active and passive voice while preserving tense and meaning.",
    "Direct and Indirect Speech": "Reported speech, tense and pronoun changes.",
    "Cloze Test": "Choose the correct missing word within a supplied passage.",
    "Sentence Arrangement": "Arrange sentences in a coherent order.",
    "Critical Reasoning": "Evaluate arguments, strengthen or weaken claims and identify inferences.",
})
SYLLABUS["Advanced Aptitude"] = {
    "Advanced Probability": "Multi-stage probability and dependent or independent events.",
    "Advanced Permutation and Combination": "Constrained counting, arrangements and selections.",
    "Conditional Probability": "Conditional probability, sample spaces and Bayes' rule.",
    "Set Theory": "Sets, operations, cardinalities and inclusion-exclusion.",
    "Mathematical Induction": "Base cases, induction hypotheses and induction steps.",
    "Mathematical Puzzles": "Self-contained mathematical deduction puzzles.",
    "Advanced Data Interpretation": "Multi-table or multi-chart data interpretation with all data supplied.",
    "Logical Grid Puzzles": "Assign entities to categories using a complete set of stated constraints.",
    "Optimization Problems": "Find feasible minima or maxima under explicit constraints.",
    "Basic Statistics": "Mean, median, mode, variance and standard deviation.",
}
SYLLABUS = {section: SYLLABUS[section] for section in (
    "Quantitative Aptitude", "Logical Reasoning", "Verbal Ability", "Advanced Aptitude")}
TOPIC_SECTION = {topic: section for section, topics in SYLLABUS.items() for topic in topics}


def fingerprint(prompt):
    return " ".join(re.findall(r"\w+", prompt.casefold()))


def canonical_topic(topic):
    return next((allowed for allowed in TOPIC_SECTION if allowed.casefold() == topic.strip().casefold()), None)


def plan_topics(count, previous, accepted, attempt):
    used = Counter(q["topic"] for q in previous + accepted if q["topic"] in TOPIC_SECTION)
    sections = tuple(SYLLABUS)
    section_counts = Counter(TOPIC_SECTION[q["topic"]] for q in previous + accepted if q["topic"] in TOPIC_SECTION)
    plan = []
    for index in range(count):
        section = min(sections, key=lambda section: section_counts[section])
        section_counts[section] += 1
        topics = SYLLABUS[section]
        minimum = min(used[topic] for topic in topics)
        topic = secrets.choice([topic for topic in topics if used[topic] == minimum])
        used[topic] += 1
        plan.append({"section": section, "topic": topic, "scope": topics[topic],
                     "variation": ("new context and values", "different wording and examples", "different question format")[(attempt + index) % 3]})
    return plan


def demo_question(spec):
    """Small, explicitly simulated exercises following the same syllabus and answer contract."""
    topic = spec["topic"]
    name = secrets.choice(("Maya", "Arjun", "Neha", "Ravi", "Leena", "Omar", "Asha", "Dev"))
    item = secrets.choice(("report", "proposal", "schedule", "summary", "presentation"))
    n = secrets.randbelow(8000) + 20
    analogy = secrets.choice((
        ("pen", "writing", "knife", "cutting"), ("brush", "painting", "scissors", "cutting"),
        ("thermometer", "temperature", "clock", "time"), ("eye", "seeing", "ear", "hearing"),
        ("author", "book", "composer", "music"),
    ))
    prompts = {
        "Tenses": (f"Choose the correct simple-present verb: {name} ___ the {item} every morning.", ["review", "reviewing", "reviews", "reviewed"]),
        "Articles": (f"In a discussion about the {item}, choose the article: {name} is ___ honest volunteer.", ["a", "the", "an", "no article"]),
        "Adjectives": (f"Which word is an adjective in '{name} wrote a clear {item}'?", [name, "wrote", "clear", item]),
        "Prepositions": (f"Choose the preposition: {name} is responsible ___ preparing the {item}.", ["at", "with", "for", "on"]),
        "Conjunctions": (f"Choose the conjunction expressing a result: {name} completed the {item}, ___ the team could begin.", ["although", "unless", "so", "before"]),
        "Subject-verb agreement": (f"Choose the verb: {name} and the team members ___ ready to discuss the {item}.", ["is", "was", "are", "be"]),
        "Parts of speech": (f"Which word is an adverb in '{name} spoke calmly about the {item}'?", [name, "spoke", "calmly", item]),
        "Vocabulary in context": (f"{name}'s {item} was concise, containing only essential details. What does 'concise' mean here?", ["Vague", "Expensive", "Brief and clear", "Unrelated"]),
        "Idioms and phrases": (f"At the meeting about the {item}, {name} told a friendly story to 'break the ice'. What does the phrase mean?", ["End the meeting", "Cause an argument", "Make people feel comfortable", "Change the deadline"]),
        "Reading comprehension": (f"Read: {name} checked the supplies, placed an order for {n} folders, and received the delivery the next day. What happened immediately before placing the order?", ["The delivery arrived", "The meeting ended", "The supplies were checked", "Payment was refunded"]),
        "Narrative sequencing": (f"Arrange the events: A. {name} reviews the {item}. B. {name} sends the final {item}. C. {name} writes the first draft.", ["A-B-C", "B-C-A", "C-A-B", "C-B-A"]),
        "Data interpretation: graphs": (f"A bar chart shows counts A={n}, B={n+5}, C={n+10}. Which category has the highest count?", ["A", "B", "C", "All are equal"]),
        "Data interpretation: 2D and 3D plots": (f"A point P has coordinates ({n}, {n+2}, {n+4}) on a 3D plot. What is its z-coordinate?", [str(n), str(n+2), str(n+4), str(n+6)]),
        "Data interpretation: maps and tables": (f"A map scale is 1 cm : {n} km. Two landmarks are 3 cm apart on the map. What distance does this represent?", [f"{n} km", f"{2*n} km", f"{3*n} km", f"{4*n} km"]),
        "Numerical computation and estimation": (f"What is {n} + 3?", [str(n+1), str(n+2), str(n+3), str(n+4)]),
        "Ratios and percentages": (f"What is 20% of {5*n}?", [str(n-2), str(n-1), str(n), str(n+1)]),
        "Powers, exponents and logarithms": (f"Simplify {n}^2 / {n}, where the exponent is 2.", ["0", "1", str(n), str(n*n)]),
        "Permutations and combinations": (f"How many distinct unordered pairs can be chosen from {n} people?", [str(n), str(n*(n-1)), str(n*(n-1)//2), str(n*n)]),
        "Series": (f"Find the next term: {n}, {n+3}, {n+6}, ...", [str(n+7), str(n+8), str(n+9), str(n+10)]),
        "Mensuration and geometry": (f"A rectangle is {n} cm long and 3 cm wide. What is its area?", [f"{n} cm²", f"{2*n} cm²", f"{3*n} cm²", f"{4*n} cm²"]),
        "Elementary statistics and probability": (f"A bag contains {n} red and {n} blue balls. One ball is drawn uniformly at random. What is the probability it is red?", ["1/4", "1/3", "1/2", "2/3"]),
        "Deduction and induction": (f"All analysts review {item}s. {name} is an analyst. What necessarily follows?", [f"{name} reviews every document", f"{name} is not an analyst", f"{name} reviews {item}s", "All reviewers are analysts"]),
        "Analogy": (f"{name} is checking this analogy: {analogy[0]} : {analogy[1]} :: {analogy[2]} : ?", ["weight", "distance", analogy[3], "price"]),
        "Numerical relations and reasoning": (f"If a ◇ b means a + 2b, what is {n} ◇ 3?", [str(n+2), str(n+3), str(n+6), str(n+9)]),
    }
    if topic not in prompts:
        # Demo mode illustrates the named concept; live mode generates full exercises.
        scope = SYLLABUS[spec["section"]][topic]
        prompt = f"Demo exercise {n}: which description matches {topic}?"
        choices = ["Operating-system process scheduling", "Database index maintenance", scope.split(".")[0].split(",")[0],
                   "Network packet routing"]
    else:
        prompt, choices = prompts[topic]
    return {"topic": topic, "prompt": prompt, "choices": choices, "correct": 2,
            "explanation": f"The correct choice for this simulated exercise is {choices[2]}."}
