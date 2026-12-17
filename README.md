# An Intelligent AI Platform for Personalized Placement Preparation

An Intelligent AI Platform for Personalized Placement Preparation brings resume and job-description analysis, skill gaps, coding practice, aptitude tests, written communication, and adaptive mock interviews into one preparation workspace. Approved senior interview experiences feed company- and role-specific retrieval. Assessments inform a roadmap with a user-selected duration and a weighted readiness report.

## Project idea

Students often use separate tools for coding, aptitude, communication, and interview preparation. This project connects those activities around a student's resume and target job. It identifies missing or weak skills, collects evidence through practice, and recommends what to study next. Readiness represents preparation progress, not a prediction or guarantee of selection.

| User role | Responsibility |
| --- | --- |
| Student | Upload a resume, set a target, practise, verify skills, search experiences, and track progress. |
| Senior | Submit structured interview experiences and follow their review status. |
| Administrator / moderator | Approve or reject pending experiences before they become retrieval evidence. |

## Preparation workflow

New accounts register with a username of 3â€“50 letters, numbers, dots, underscores or hyphens, starting with a letter or number. Sign-in and Profile display Username. Existing email-based accounts, including administrator accounts such as `admin@example.com`, continue using their original email address in the Username field with the same password and role. The backend stores account identifiers in an independent unique `users.username` column. Existing email-shaped usernames remain unchanged. API requests using the old `email` key and responses containing that key remain supported for older clients. Migration 0003 makes PostgreSQL usernames independent and temporarily synchronizes the legacy email column with a trigger so older instances can finish serving requests. For an existing deployment, apply revision 0003 first, deploy the username-only backend, and verify `/api/health` reports `account_schema: independent-username-v1`. Only then apply revision 0004 to remove the legacy `email` column and temporary trigger. The final database stores only `username`; existing email-shaped login values, passwords, roles, profiles, and sessions are preserved. Do not roll back the backend to an email-column version without first downgrading the schema to 0002. Demo SQLite upgrades its local account column on startup. Public registration still permits only student/senior roles. The privileged administrator/moderator CLI and its `--email` argument remain compatible.

1. **Register and sign in:** credentials are checked and a database-backed session is created.
2. **Upload a resume and save a target:** text is extracted from a text-based PDF; AI extracts resume facts and required/preferred job skills.
3. **Review skill gaps:** compare requirements with resume claims and assessment evidence. Skills appear as evidenced, weak, or unverified.
4. **Verify a skill:** start a three-question focused interview from the Skill gaps page, independently of the regular mock interview.
5. **Practise:** generate 1â€“50 coding, aptitude, or communication questions and review structured results after submission.
6. **Complete a mock interview:** answer five adaptive questions by typing or transcribing recorded speech.
7. **Search experiences:** retrieve matching approved senior submissions first; use supported public evidence when no approved match exists in live mode.
8. **Follow a roadmap:** choose a duration in weeks or months, generate a plan around required gaps and weak topics, then save task completion.
9. **Track readiness:** review the latest relevant assessments, completed regular interview, and required-skill coverage for the current target.

## System architecture

```mermaid
flowchart TD
    Browser[Student, senior, or reviewer browser] --> UI[React frontend on Vercel]
    UI -->|Same-origin /api requests| Proxy[Vercel API rewrite]
    Proxy --> API[FastAPI backend on Render]
    API --> Auth[Authentication and role checks]
    API --> Practice[Tests, interviews, skill evidence, reports]
    API --> Graph[LangGraph preparation workflow]
    API --> DB[(Neon PostgreSQL and pgvector)]
    Graph --> NVIDIA[NVIDIA text generation API]
    Graph --> RAG[Approved-experience retrieval]
    RAG --> DB
    RAG --> Embeddings[Local MiniLM through ONNX Runtime]
    Graph -->|No approved match| Sources[Public-source tools]
    Sources --> Tavily[Optional Tavily search API]
    Sources --> Pages[Allowed public pages]
    API -->|Recorded speech| Audio[NVIDIA transcription API]
```

The browser requests relative `/api` paths. In production, `frontend/vercel.json` forwards these to the Render API while the browser retains the frontend origin and same-origin session cookies. Locally, Vite proxies API calls to FastAPI; FastAPI can also serve the built frontend directly.

LangGraph routes operations to resume analysis, job-description analysis, gap calculation, grading, interview generation, roadmap generation, or retrieval-based guidance. Resume and job analysis converge before gap calculation; public-source lookup precedes guidance generation. These are workflow nodes inside the backend, rather than separately deployed services.

## Technologies used

| Technology | Purpose |
| --- | --- |
| React 19 and TypeScript | Typed, component-based student, senior, and reviewer interfaces. |
| Vite 7 | Frontend development server, local API proxy, and production build. |
| CSS and Lucide React | Responsive layouts, shared visual styles, and icons. |
| Python, FastAPI, Uvicorn | HTTP API, sessions, uploads, application lifecycle, and server runtime. |
| Pydantic | Validation of user input and structured AI responses. |
| LangGraph | Routing and coordination of preparation operations. |
| NVIDIA chat API | Extraction, question generation, answer review, and recommendations. Render selects `nvidia/nemotron-3.5-super-vl-120b-a12b`. |
| NVIDIA audio API | English transcription using `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning`. |
| MiniLM, ONNX Runtime, Hugging Face tokenizers | Local CPU generation of normalized 384-dimensional vectors using `sentence-transformers/all-MiniLM-L6-v2`. No PyTorch inference runtime is required. |
| SQLAlchemy and Psycopg | Data models, transactions, and PostgreSQL connections. |
| Neon PostgreSQL and pgvector | Persistent accounts, sessions, preparation records, experiences, and vectors. |
| SQLite | Local demo and isolated integration-test storage. |
| Alembic | Versioned live database migrations. |
| pypdf | Text extraction from text-based resume PDFs. |
| Argon2 | Password hashing. |
| Tavily, optional | Public interview-evidence discovery when approved retrieval finds no match. |
| Docker, Render, Vercel | Packaging, backend hosting, and frontend hosting. |
| pytest, Node test runner, TypeScript compiler | Integration checks, startup checks, and frontend validation. |

## Component guide

### Backend components

| Component | What it does |
| --- | --- |
| `backend/main.py` | FastAPI endpoints for authentication, resumes, targets, assessments, interviews, skill verification, moderation, transcription, roadmaps, and reports. Coordinates persistence and coach operations. |
| `backend/coach.py` | NVIDIA requests, structured AI contracts, LangGraph nodes, extraction, feedback, recommendations, indexing, retrieval, and cited guidance. |
| `backend/db.py` | SQLAlchemy entities and sessions, demo/live database selection, foreign keys, and Neon DNS recovery. |
| `backend/embeddings.py` | Downloads/caches MiniLM assets and runs bounded CPU embedding inference. |
| `backend/aptitude_syllabus.py` | Defines allowed topics/scopes, balances topic planning, fingerprints recent prompts, and supplies simulated demo exercises. |
| `backend/communication_questions.py` | Plans varied scenarios and supplies an authored practice bank for repeated generation or supported provider failures. |
| `backend/web_sources.py` | Discovers and filters sources, fetches permitted pages, caches results, and records provenance. |
| `backend/content.py` | Built-in assessment catalog and labeled demo experience. |
| `backend/cli.py` | Creates administrator or moderator accounts from the command line. |
| `migrations/` | Alembic schema migrations for PostgreSQL. |

### Frontend and deployment components

| Component | What it does |
| --- | --- |
| `frontend/src/main.tsx` | Main application, navigation, authentication, and preparation pages. |
| `frontend/src/api.ts` | Shared API types, same-origin requests, uploads, and readable errors. |
| `frontend/src/DynamicTests.tsx` | Test creation, question display, submissions, results, and aptitude re-evaluation. |
| `frontend/src/AptitudeTopics.tsx` | Displays the backend syllabus and subtopic scopes. |
| `frontend/src/InterviewAnswer.tsx` | Typed-answer and microphone recording controls. |
| `frontend/src/StructuredContent.tsx` | Formats interview questions and feedback into readable sections. |
| `frontend/src/CodingPrompt.tsx` | Presents tasks, signatures, examples, constraints, and complexity requirements. |
| `frontend/src/AnswerExplanation.tsx` | Displays explanations as readable steps. |
| `frontend/src/serverStartup.ts` | Waits for backend readiness with bounded health retries and manual retry. |
| `frontend/src/styles.css` | Shared typography, layouts, forms, results, and responsive styling. |
| `frontend/vercel.json` | Vite deployment settings and `/api` forwarding to Render. |
| `Dockerfile` | Builds frontend/backend, caches embedding assets, and runs Uvicorn as a non-root user. |
| `render.yaml` | Defines the backend service, region, health check, and environment settings. |
| `start-live.ps1` | Launches the configured local WSL live environment and supports privileged-account creation. |

## Data storage

| Table | Stored information |
| --- | --- |
| `users` | Identity, password hash, role, profile, resume analysis, and target job. |
| `logins` | Session token hashes, user references, and expiry times. |
| `preparation_records` | Target-scoped tests, results, interviews, skill-check metadata, and roadmap progress as structured JSON. |
| `experiences` | Senior submissions, authors, company/role, moderation status, and content. |
| `experience_chunks` | Experience text chunks and 384-dimensional vectors. |

Foreign keys connect user records and experience chunks. Unique constraints and version checks help prevent conflicting updates. Demo vectors use JSON; live vectors use pgvector.

## Readiness calculation

| Component | Weight |
| --- | ---: |
| Coding | 30% |
| Aptitude | 20% |
| Communication | 15% |
| Regular mock interview | 20% |
| Required-skill coverage | 15% |

The latest relevant assessments and latest completed regular interview are used for the current target. Required-skill coverage is the percentage of required skills marked evidenced. Resume claims can initially supply evidence, and completed skill checks can update it. The overall weighted score remains pending until all five components are available.

## Assessment details

Aptitude submissions send the question, all four options, and the selected answer to a fresh AI analysis, excluding the stored answer key. The model returns the exact correct option text; the backend maps it to a unique option and computes 100 or 0 points. Ambiguous or unmatched output leaves saved scores unchanged. `Re-evaluate answer` uses the original saved selection to repair older results and updates the existing aggregate assessment rather than adding another one. Older attempts without a recorded selection cannot be re-evaluated this way. Repeated normal submissions still return the saved result. AI reasoning can still be mistaken; this validation prevents an independently returned option index from contradicting the selected answer text.

New aptitude tests follow the expanded syllabus in `backend/aptitude_syllabus.py`: **Quantitative Aptitude**, **Logical Reasoning**, **Verbal Ability**, and **Advanced Aptitude**. The earlier concepts are retained, and the requested topics and subtopics are included. The syllabus viewer displays each topic's scope. Planning balances sections and rotates less-practiced concepts; live generation varies contexts, values, wording, passages and distractors. Independent verification checks both content and answer validity. Target-role mode changes context only. Graph and non-verbal questions must include all required text data, labeled grids or coordinates instead of relying on absent images. The latest 200 prompts and the current test are excluded from normalized repeats. Previously saved tests are preserved.

Communication tests rotate six topic families: professional emails, self introductions, project explanations, teamwork/conflict resolution, client communication, and presentations/feedback. The generator receives specific scenarios with a project context, purpose, audience, and response constraint. It excludes the most recent 200 communication prompts for the current target and all prompts already accepted in the new test. Valid questions are kept and only missing positions are requested again, with a changed topic for replacements. Requests are bounded to one per five questions plus two replacements; repeated output or provider failures use the authored practice bank to complete the requested count. Each topic has 240 task/context/constraint combinations. Older questions can be reused after they leave the recent-history window, supporting continued practice without a permanent exclusion list. Answer evaluation is unchanged.

The student sidebar has a dedicated **Skill gaps** page, separate from **Resume & target**. Each listed skill has a **Verify skill** action that starts a three-question adaptive mock interview focused on that skill, with typed answers or the existing voice transcription control. After all three answers, the average score updates that skill's evidence: at least 70 is evidenced; below 70 is weak. In-progress checks do not change evidence. The latest completed evidence is used, and students can verify again. Skill checks are saved under the existing interview records with focus metadata, isolated by student and target job; no database migration is needed. They update skill coverage but do not replace or complete the regular five-question mock interview component of the readiness report.

Both interview flows display question sections with separate examples, input/output, constraints, and follow-ups when applicable. Older inline prompts are formatted at display time without changing their stored text. After submission, the result panel separates the submitted answer, step-by-step evaluation, strengths, improvements, and a structured reference answer with code blocks when useful. Reference answers are generated with grading and are never included in an active question's response. Older saved feedback remains readable but does not gain a reference answer retroactively.

## Local demo

On page opening, the frontend requests `/api/health` through Vercel to wake the Render backend before loading the session or login screen. A startup screen waits for JSON readiness, retries read-only health checks for up to 90 seconds, and offers a manual retry if the service remains unavailable. Each request times out after 15 seconds. Closing the page cancels startup retries. This does not keep the server awake indefinitely or prevent Render from sleeping after inactivity. Login and other write requests are never automatically replayed. Run the startup tests with `node --test tests/serverStartup.test.mjs` from `frontend` using Node.js 24 (or a Node.js version supporting TypeScript type stripping).

Use Python 3.12+ and Node.js 22.12+. The demo creates its SQLite database on first launch. It uses simulated extraction and scoring, local token-vector search, and a labeled sample Amazon interview experience. Demo scores are not live AI assessments; audio transcription still requires NVIDIA access.

In PowerShell, from the project folder:

```powershell
python -m venv .venv
$env:APP_MODE = "demo"
& ./.venv/Scripts/python.exe -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
& ./.venv/Scripts/python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

If your Windows host blocks native Python wheels, build the frontend with PowerShell as above and run the backend from WSL:

```bash
cd /mnt/c/Intelligent-AI-Platform
python3 -m venv ~/.venvs/placement-studio
~/.venvs/placement-studio/bin/python -m pip install -r requirements.txt
~/.venvs/placement-studio/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open [An Intelligent AI Platform for Personalized Placement Preparation](http://localhost:8000/) or [FastAPI interactive docs](http://localhost:8000/docs). For frontend editing, run `npm.cmd --prefix frontend run dev` with FastAPI running on port 8000 and open [Vite](http://localhost:5173/).

### Demo walkthrough

1. Register as a student. Upload a text-based PDF with a Skills section and save a target for **Amazon** and **Software Development Engineer**. Use a description such as `Required: Python, SQL, Trees` and `Preferred: Git` on separate lines.
2. Review the skill gaps. Submit a short attempt for **Group Order Totals** to see weak SQL evidence. Complete aptitude and communication and answer five mock interview questions.
3. Search interview experiences for `SQL joins` using the same company and role. Open the cited experience. Generate a roadmap, complete a task, and open the readiness report.
4. Register as a senior in a separate browser profile, submit an experience, and confirm its pending status. Create a moderator with the command below. Sign in as that moderator, approve the experience, then search as the student using the matching company and role.

```powershell
& ./.venv/Scripts/python.exe -m backend.cli create-moderator --email moderator@example.test --name Moderator
```

The readiness report uses the latest assessment in each category and the latest completed interview for the current target. It shows an overall score after all five components are available. Coding review is static and written communication assesses the submitted text. Scanned PDF OCR is not supported. Recorded English speech can be transcribed to editable text; pronunciation and vocal delivery are not graded.

## Start live mode on Windows

With the frontend built, the live requirements installed in the WSL virtual environment, and the Neon schema migrated, run `./start-live.ps1` from PowerShell. It starts the app on http://localhost:8000 and resolves the Neon hostname per launch. For this local configuration use `APP_ORIGIN=http://localhost:8000`. To run the credential-free demo with a live `.env` present, prefix the Linux launch command with `APP_MODE=demo`.

## Live configuration and deployment

Copy `.env.example` to `.env`, set `APP_MODE=live`, and supply:

| Setting | Value |
| --- | --- |
| `APP_ORIGIN` | The exact frontend HTTPS origin, such as the production Vercel origin |
| `DATABASE_URL` | A Neon PostgreSQL connection string with TLS enabled |
| `NVIDIA_API_KEY` | A server-side NVIDIA API key |
| `NVIDIA_MODEL` | An available NVIDIA chat model with structured output support |

Use a Neon role with permission to enable pgvector and run migrations. Live mode sends text needed for model requests to NVIDIA and uses MiniLM through local ONNX Runtime inference to embed experience text and search queries. Configure network access for the first embedding model download or provision its cache before launch. Keep the database, resume data, and credentials private.

```bash
docker build -t placement-studio .
docker run --rm --env-file .env placement-studio python -m alembic upgrade head
docker run --rm -it --env-file .env placement-studio python -m backend.cli create-moderator --email moderator@example.com --name Moderator
docker run -d --name placement-studio --env-file .env -p 127.0.0.1:8000:8000 placement-studio
```

Point your HTTPS reverse proxy at the container. Use `GET /api/health` for database-backed health checks. Apply Alembic migrations before starting new application instances, and back up the database before schema changes. Review moderation and retention practices for the intended deployment. A demo-only image can use `--build-arg INSTALL_LIVE=false` and a writable persistent volume at `/data` for SQLite.

### Vercel, Render, and Neon deployment workflow

1. Configure a Neon PostgreSQL database and provide its TLS-enabled `DATABASE_URL` to Render.
2. Deploy the Docker backend using `render.yaml` and supply the backend environment settings above. Optional `TAVILY_API_KEY` enables public discovery.
3. Apply `python -m alembic upgrade head` against the intended live database before serving requests. Live startup does not automatically create the schema.
4. In Vercel, choose root directory `frontend`, framework Vite, build command `npm run build`, and output directory `dist`.
5. Retain the `/api` rewrite in `frontend/vercel.json`; update the destination if the Render hostname changes.
6. Set Render's `APP_ORIGIN` to the exact production frontend origin and redeploy as necessary.
7. Check `/api/health`, then sign in and verify a preparation workflow through Vercel.

### Administrator account

Create a privileged account through the CLI, which prompts for a password and confirmation:

```powershell
& ./.venv/Scripts/python.exe -m backend.cli create-administrator --email admin@example.com --name Administrator
```

For the configured WSL launcher, use `./start-live.ps1 -CreateAdministrator -Email admin@example.com`. Sign in with that account to review pending experiences. The CLI also supports `create-moderator`.

## Verification

```powershell
& ./.venv/Scripts/python.exe -m pytest -q
npm.cmd --prefix frontend run build
```

The integration tests use a temporary SQLite database. Dynamic tests generate questions in batches of five and validate the complete set before saving it. Students choose 1â€“50 questions and a coding language. Completed attempts contribute one aggregate assessment per test; retrying an answered question returns its saved result. Administrators review pending experiences. Create an administrator from PowerShell with ./start-live.ps1 -CreateAdministrator -Email admin@example.com. The database layer resolves Neon through DNS over HTTPS when local DNS fails, so CLI commands and the app share the same recovery behavior. They cover text extraction, skill evidence, objective scoring, assessment feedback, interview adaptation and duplicate submissions, persisted roadmap progress, account isolation, experience approval and rollback, retrieval, and invalid model responses. Test PostgreSQL migrations and retrieval against a dedicated database before deploying.


## Public preparation references

Approved senior experiences remain the first source. In live mode, a LangGraph public-source node runs only when approved retrieval has no match. Fallback answers and displayed sources are restricted to **Candidate/community reports** and **Employer guidance**; generic educational guides are excluded.

The catalog tools fetch bounded HTTPS pages, respect published robot rules, exclude scripts and navigation, cache results for ten minutes, and return short source excerpts with links and retrieval dates. Blocked or unavailable pages appear as links only and are excluded from answer evidence. External content is used for student guidance and is not inserted into the approved senior experience corpus.

When approved senior retrieval finds no match, public search also targets LeetCode Discuss, GeeksforGeeks interview experiences, Glassdoor, AmbitionBox, Reddit, InterviewBit, engineering/candidate blogs, and other public sources. Set `TAVILY_API_KEY` in the backend environment (Render service â†’ Environment) and redeploy to enable live discovery. Create a key at https://app.tavily.com. Never put this key in frontend variables. Without a key, live discovery is disabled; permitted catalog references may still be available. Platform search links and generic guides are excluded from answer evidence. No database migration is needed.

Each uncached fallback makes eight basic search requests (up to eight credits), with four requests in parallel and a ten-minute process cache. Search outages, limits, and empty results degrade to links. Indexed snippets are labeled as such, and the app never fetches arbitrary blog URLs or bypasses site sign-in/paywalls. Candidate accounts are anecdotal, role/level matches are not guaranteed, and unavailable sources cannot support an answer. Search terms include only the requested company, role, and question; resumes and student profiles are not sent to the search service.

Public fallback answers and displayed sources are restricted to employer guidance and candidate/community reports. Generic educational/public guides and platform search links are removed entirely. If neither allowed category is available, the app reports that no matching evidence was found instead of substituting general preparation material. Article text and URLs determine whether GeeksforGeeks, InterviewBit, or blog content describes an interview experience; generic question lists are not automatically labeled candidate reports. Employer labels are restricted to recognized employer domains. Approved senior RAG remains the first source.

Approved experience retrieval normalizes company spacing and case, and recognizes DSE, SDE, and MLE role abbreviations. It combines semantic and keyword rankings, removes duplicate excerpts, and uses matching company-role evidence for broad interview-process or preparation queries. Pending and rejected submissions remain excluded. Specific unrelated queries still require keyword or semantic relevance before an excerpt is returned. Existing embeddings remain compatible; no reindex is required for this ranking change.

## Current limitations

- Coding evaluation is static AI review without sandboxed execution.
- Resume parsing requires a text-based PDF; scanned-document OCR is unavailable.
- Speech becomes a text answer; pronunciation and delivery are not evaluated.
- AI questions, grading, and guidance can contain errors despite validation.
- Public evidence can be unavailable, anecdotal, or mismatched to the requested role or level.
- Live services depend on provider availability and limits; free hosting can introduce cold starts.


## License

This project is licensed under the [MIT License](LICENSE).

### Skill name normalization

Live resume and job-description extraction returns document-scoped `skill_forms` metadata: each listed skill's canonical name and established aliases/short forms. This happens in the existing extraction request, without a separate normalization model call. Skill-gap matching uses this saved metadata for resume skills, job requirements and assessment topics. Conflicting abbreviations are not merged, and related technologies must not be treated as synonyms. Existing records without metadata still support case-insensitive exact matching; reanalyze the resume and target to generate metadata. The demo parser reads explicitly labeled skill/requirement lists and does not perform AI normalization. No database migration is required because analyses are stored as JSON.

### Interview scoring rubric

Live interview feedback identifies the question domain and generates a question-specific rubric in the same model call as evaluation. Each criterion contains `criterion`, `max_marks`, `awarded_marks`, and `rationale`. Instructions require applicable, non-overlapping criteria, partial credit, technically equivalent approaches, no repeated deductions for the same mistake, and full marks when every question requirement is met. Python validation rejects weights that do not total 100, duplicate criteria, excessive criterion awards, fractional marks, or final scores inconsistent with criterion awards; it does not silently rescale scores. Invalid model feedback follows the existing analysis-error path rather than persisting an inconsistent grade. Existing feedback fields and the structured reference-answer sections remain; new interview feedback requires 3–5 steps and an empty legacy `sample_answer`. Coding and communication scoring instructions are unchanged. Demo interview scoring remains a labeled simulation. Arithmetic validation does not establish the model's semantic grading accuracy; that requires expert-reviewed examples.

### Interview question duplicate protection

Mock interviews and focused skill verification check generated prompts against answered and active questions belonging to the same student and target job, including previous sessions. Checks normalize case, Unicode, whitespace, punctuation and numeric substitutions, compare the core Question/Task section when present, and reject high token overlap or sequence similarity. Rejected prompts are supplied to the next generation attempt; up to three candidates are requested. Exhaustion returns a retryable 503 without saving the answer, score, or next question, preserving the active session. Difficulty adaptation, selected skills, and scoring rules remain unchanged. Demo mode rotates distinct scenario templates. These deterministic checks catch exact and near-textual duplicates, but cannot guarantee detection of every semantic paraphrase.

### Adaptive coding practice

New coding tests started in the frontend request `adaptive_coding: true`. Students select 1–50 questions and Python, Java, C++, or JavaScript; the backend generates only the first question at Medium. After each static code review, scores of at least 80 raise the next difficulty one level, 50–79 retain it, and below 50 lower it, bounded by Easy and Hard. The next generation receives recent submitted answers, scores, and improvement feedback.

The generator first considers unused questions in approved senior reports matching the target company and role. It adapts relevant coding questions to the language and difficulty while preserving their concept; returned provenance must identify a supplied report and question index. Behavioral/noncoding reports do not qualify. If no relevant unused coding question is available, the model must choose a section and subtopic from `backend/coding_syllabus.json`, containing the supplied 26-section, 370-topic DSA syllabus. Canonical syllabus membership and returned source identifiers are validated. This is structured senior-question retrieval, without additional web searches or embedding calls. Source relevance, concept preservation and actual question difficulty remain model judgments.

Exact and near-duplicate checks run against previous coding prompts for the same student and target. Generation retries up to three times and requires the structured coding headings. Each question displays its difficulty and senior/syllabus origin. Senior reports are labeled as guidance, not guaranteed employer questions. Demo mode uses explicitly simulated syllabus prompts, without AI generation.

Evaluation and next-question generation are separate requests: `/api/tests/{id}/questions/{qid}/submit` saves the answer and score, then the frontend calls `/api/tests/{id}/next`. If generation fails, saved progress remains available and a Generate next question button retries without regrading. The server will not generate ahead of an unanswered question. Completed tests produce one aggregate coding assessment only after the requested total is answered. Optimistic record versions protect concurrent updates. Existing saved batch tests and older clients that omit `adaptive_coding` keep their original behavior; aptitude, communication, mock interviews and skill verification retain their own workflows. All new state lives in existing JSON preparation records, so no database migration is required.

When no approved senior candidates exist, coding generation explicitly enters `syllabus_only` mode. The backend selects a syllabus section/subtopic, prioritizing unused concepts, and supplies that focused scope to the model. Each retry uses a different section and receives validation feedback explaining rejection. Minor case/punctuation differences in returned syllabus labels are canonicalized; source provenance and duplicate checks still apply. This avoids repeatedly requesting the same popular problem from the full syllabus.

### Configurable learning-roadmap duration

Students choose 1–52 weeks or 1–12 months in Learning roadmap. Month-based plans use four planning weeks per month, explicitly explained in the UI: three months produces a 12-week plan, rather than calendar dates. Generation uses the target role, ranked required skill gaps, and weak assessment topics, with pacing adjusted to the total duration. Long plans are generated in batches of up to four absolute week numbers so each model response stays within its output limit; recent tasks guide later batches. Missing or out-of-range weeks reject the new plan without overwriting the saved plan.

The API accepts `POST /api/roadmaps/current` with `{"duration":3,"unit":"months"}` and stores `duration`, `unit`, `weeks` and `tasks` in the existing roadmap JSON. Requests without a body retain an existing plan's duration, defaulting to four weeks for older plans. Task updates preserve duration metadata. Task identity includes its week, topic and activity; regeneration retains completed status for an unchanged task in the same week, including tasks from legacy four-week plans. Existing plan data remains readable without a database migration.
