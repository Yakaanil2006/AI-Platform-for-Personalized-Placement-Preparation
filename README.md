# An Intelligent AI Platform for Personalized Placement Preparation

An Intelligent AI Platform for Personalized Placement Preparation brings resume and job-description analysis, skill gaps, coding practice, aptitude tests, written communication, and adaptive mock interviews into one preparation workspace. Approved senior interview experiences feed company- and role-specific retrieval. Assessments inform a four-week roadmap and a weighted readiness report.

The interface redesign follows [Unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky ([@heydamir](https://x.com/heydamir)), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The adapted presentation uses a paper-and-ink study workspace, restrained green accents, consistent spacing, and responsive layouts. Application behavior and backend services are unchanged.

Aptitude submissions send the question, all four options, and the selected answer to a fresh AI analysis, excluding the stored answer key. The model returns the exact correct option text; the backend maps it to a unique option and computes 100 or 0 points. Ambiguous or unmatched output leaves saved scores unchanged. `Re-evaluate answer` uses the original saved selection to repair older results and updates the existing aggregate assessment rather than adding another one. Older attempts without a recorded selection cannot be re-evaluated this way. Repeated normal submissions still return the saved result. AI reasoning can still be mistaken; this validation prevents an independently returned option index from contradicting the selected answer text.

New aptitude tests follow the supplied 24-topic syllabus in `backend/aptitude_syllabus.py`: **Verbal Aptitude** (basic grammar, vocabulary, idioms/phrases, reading comprehension, narrative sequencing), **Quantitative Aptitude** (data interpretation with graphs/2D/3D plots/maps/tables; numerical computation and estimation; ratios/percentages; powers/exponents/logarithms; permutations/combinations; series; mensuration/geometry; elementary statistics/probability), and **Analytical Aptitude** (deduction/induction, analogy, numerical relations/reasoning). Topic planning balances sections and rotates less-practiced concepts. Generation must use the exact planned topics; independent verification also checks the question content against the syllabus before it is saved. Target-role mode changes context only and cannot introduce technical job-knowledge questions. New wording, values, passages, examples, and distractors are requested, and the latest 200 aptitude prompts plus the current test are excluded from exact normalized repeats. Graph/plot/map questions supply explicit text data, coordinates, scales, or tables instead of referring to a missing image. The frontend displays the same syllabus through `/api/aptitude/syllabus`. Previously saved tests are preserved.

Communication tests rotate six topic families: professional emails, self introductions, project explanations, teamwork/conflict resolution, client communication, and presentations/feedback. The generator receives specific scenarios with a project context, purpose, audience, and response constraint. It excludes the most recent 200 communication prompts for the current target and all prompts already accepted in the new test. Valid questions are kept and only missing positions are requested again, with a changed topic for replacements. Requests are bounded to one per five questions plus two replacements; repeated output or provider failures use the authored practice bank to complete the requested count. Each topic has 240 task/context/constraint combinations. Older questions can be reused after they leave the recent-history window, supporting continued practice without a permanent exclusion list. Answer evaluation is unchanged.

The student sidebar has a dedicated **Skill gaps** page, separate from **Resume & target**. Each listed skill has a **Verify skill** action that starts a three-question adaptive mock interview focused on that skill, with typed answers or the existing voice transcription control. After all three answers, the average score updates that skill's evidence: at least 70 is evidenced; below 70 is weak. In-progress checks do not change evidence. The latest completed evidence is used, and students can verify again. Skill checks are saved under the existing interview records with focus metadata, isolated by student and target job; no database migration is needed. They update skill coverage but do not replace or complete the regular five-question mock interview component of the readiness report.

Both interview flows display question sections with separate examples, input/output, constraints, and follow-ups when applicable. Older inline prompts are formatted at display time without changing their stored text. After submission, the result panel separates the submitted answer, step-by-step evaluation, strengths, improvements, and a structured reference answer with code blocks when useful. Reference answers are generated with grading and are never included in an active question's response. Older saved feedback remains readable but does not gain a reference answer retroactively.

## Local demo

On page opening, the frontend requests `/api/health` through Vercel to wake the Render backend before loading the session or login screen. A startup screen waits for JSON readiness, retries read-only health checks for up to 90 seconds, and offers a manual retry if the service remains unavailable. Each request times out after 15 seconds. Closing the page cancels startup retries. This does not keep the server awake indefinitely or prevent Render from sleeping after inactivity. Login and other write requests are never automatically replayed. Run the startup tests with `node --test tests/serverStartup.test.mjs` from `frontend` using Node.js 24 (or a Node.js version supporting TypeScript type stripping).

Use Python 3.12+ and Node.js 22.12+. The demo creates its SQLite database on first launch. It uses deterministic extraction and scoring, a local token-vector search, and a labeled sample Amazon interview experience.

In PowerShell, from the project folder:

```powershell
python -m venv .venv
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

The readiness report uses the latest assessment in each category and the latest completed interview for the current target. It shows an overall score after all five components are available. Coding review is static and written communication assesses the submitted text. Scanned PDF OCR and voice assessment are outside this release.

## Start live mode on Windows

With the frontend built, the live requirements installed in the WSL virtual environment, and the Neon schema migrated, run `./start-live.ps1` from PowerShell. It starts the app on http://localhost:8000 and resolves the Neon hostname per launch. For this local configuration use `APP_ORIGIN=http://localhost:8000`. To run the credential-free demo with a live `.env` present, prefix the Linux launch command with `APP_MODE=demo`.

## Live configuration and deployment

Copy `.env.example` to `.env`, set `APP_MODE=live`, and supply:

| Setting | Value |
| --- | --- |
| `APP_ORIGIN` | The exact HTTPS origin serving the frontend and API |
| `DATABASE_URL` | A Neon PostgreSQL connection string with TLS enabled |
| `NVIDIA_API_KEY` | A server-side NVIDIA API key |
| `NVIDIA_MODEL` | An available NVIDIA chat model with structured output support |

Use a Neon role with permission to enable pgvector and run migrations. Live mode sends text needed for model requests to NVIDIA and uses a local sentence-transformers model to embed experience text and search queries. Configure network access for the first embedding model download or provision its cache before launch. Keep the database, resume data, and credentials private.

```bash
docker build -t placement-studio .
docker run --rm --env-file .env placement-studio python -m alembic upgrade head
docker run --rm -it --env-file .env placement-studio python -m backend.cli create-moderator --email moderator@example.com --name Moderator
docker run -d --name placement-studio --env-file .env -p 127.0.0.1:8000:8000 placement-studio
```

Point your HTTPS reverse proxy at the container. Use `GET /api/health` for database-backed health checks. Apply Alembic migrations before starting new application instances, and back up the database before schema changes. Review moderation and retention practices for the intended deployment. A demo-only image can use `--build-arg INSTALL_LIVE=false` and a writable persistent volume at `/data` for SQLite.

## Verification

```powershell
& ./.venv/Scripts/python.exe -m pytest -q
npm.cmd --prefix frontend run build
```

The integration tests use a temporary SQLite database. Dynamic tests generate questions in batches of five and validate the complete set before saving it. Students choose 1–50 questions and a coding language. Completed attempts contribute one aggregate assessment per test; retrying an answered question returns its saved result. Administrators review pending experiences. Create an administrator from PowerShell with ./start-live.ps1 -CreateAdministrator -Email admin@example.com. The database layer resolves Neon through DNS over HTTPS when local DNS fails, so CLI commands and the app share the same recovery behavior. They cover text extraction, skill evidence, objective scoring, assessment feedback, interview adaptation and duplicate submissions, persisted roadmap progress, account isolation, experience approval and rollback, retrieval, and invalid model responses. Test PostgreSQL migrations and retrieval against a dedicated database before deploying.


## License

This project is licensed under the [MIT License](LICENSE).

## Public preparation references

When approved senior experiences do not match a student's search, the LangGraph public-reference node selects pages from a maintained catalog. It supports Amazon and Microsoft employer guidance plus GeeksforGeeks machine-learning, SQL, and data-structure preparation resources. Employer pages retain their stated scope. GeeksforGeeks is labeled as independent educational material.

The catalog tools fetch bounded HTTPS pages, respect published robot rules, exclude scripts and navigation, cache results for ten minutes, and return short source excerpts with links and retrieval dates. Blocked or unavailable pages appear as links only and are excluded from answer evidence. External content is used for student guidance and is not inserted into the approved senior experience corpus.

When approved senior retrieval finds no match, public search also targets LeetCode Discuss, GeeksforGeeks interview experiences, Glassdoor, AmbitionBox, Reddit, InterviewBit, engineering/candidate blogs, and other public sources. Set `TAVILY_API_KEY` in the backend environment (Render service → Environment) and redeploy to enable live discovery. Create a key at https://app.tavily.com. Never put this key in frontend variables. Without a key, the app provides platform search links and the existing reference catalog; it does not pretend a live search ran. No database migration is needed.

Each uncached fallback makes eight basic search requests (up to eight credits), with four requests in parallel and a ten-minute process cache. Search outages, limits, and empty results degrade to links. Indexed snippets are labeled as such, and the app never fetches arbitrary blog URLs or bypasses site sign-in/paywalls. Candidate accounts are anecdotal, role/level matches are not guaranteed, and unavailable sources cannot support an answer. Search terms include only the requested company, role, and question; resumes and student profiles are not sent to the search service.

Public fallback answers and displayed sources are restricted to employer guidance and candidate/community reports. Generic educational/public guides and platform search links are removed entirely. If neither allowed category is available, the app reports that no matching evidence was found instead of substituting general preparation material. Article text and URLs determine whether GeeksforGeeks, InterviewBit, or blog content describes an interview experience; generic question lists are not automatically labeled candidate reports. Employer labels are restricted to recognized employer domains. Approved senior RAG remains the first source.

Approved experience retrieval normalizes company spacing and case, and recognizes DSE, SDE, and MLE role abbreviations. It combines semantic and keyword rankings, removes duplicate excerpts, and uses matching company-role evidence for broad interview-process or preparation queries. Pending and rejected submissions remain excluded. Specific unrelated queries still require keyword or semantic relevance before an excerpt is returned. Existing embeddings remain compatible; no reindex is required for this ranking change.
