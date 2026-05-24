# Multi-Agent Job Application Engine

A 7-agent system that turns a job description and a resume into a full, hiring-manager-ready
application package: gap analysis, ATS-safe cover letter, portfolio match, ATS score,
and tailored interview prep — with a reflection loop that critiques and rewrites its own
output before shipping.

Built to demonstrate **long-chain reasoning + multi-agent collaboration** without a heavyweight
framework. Pure async Python, OpenAI-compatible, runs locally or as an API.

---

## Why this exists

Job hunting is repetitive grunt work that punishes inattention. Every JD demands a tailored
cover letter, a re-ordered portfolio, ATS keyword tuning, and gap-aware interview prep.
Doing this by hand for 20 roles eats a weekend. Doing it with a single LLM prompt produces
generic slop that gets filtered out.

This engine splits the job into 7 specialists, runs them in the right order with the right
context, and includes a critic that catches overclaiming before it leaves the system.

---

## Architecture

```
   [JD URL/text]                    [Resume PDF/DOCX/TXT]
        │                                    │
        ▼                                    ▼
   parse_jd  ───┐                  ┌──── parse_resume      (parallel)
                ▼                  ▼
              analyze_gap (fit score 0-100, matched/missing/transferable)
                │
        ┌───────┼─────────────────┐
        ▼       ▼                 ▼
  match_portfolio   score_ats   interview_prep             (parallel)
        │       │
        └───┬───┘
            ▼
     write_cover_letter
            │
            ▼
        critique  ──[high severity]──►  rewrite + re-critique  (1 retry)
            │
            ▼
   JobApplicationPackage
```

**7 agents, each with a focused system prompt and a Pydantic-validated output schema:**

| Agent | Role | Output schema |
|---|---|---|
| `parse_jd` | Extract structured JD (skills, ATS keywords, seniority) | `JDStructured` |
| `parse_resume` | PDF/DOCX/TXT → structured resume | `ResumeStructured` |
| `analyze_gap` | Honest fit score, matched/missing/transferable skills | `GapAnalysis` |
| `match_portfolio` | Pick best 3 projects, suggest new ones to close gaps | `PortfolioMatch` |
| `score_ats` | Deterministic keyword scan + LLM-judged formatting score | `ATSScore` |
| `write_cover_letter` | Tailored, no-cliché letter sized to seniority | `CoverLetter` |
| `critique` | Brutal hiring-manager review; triggers rewrite if high-severity | `CriticVerdict` |

**Reflection loop:** if the critic flags a high-severity issue (overclaiming, factual drift,
ATS-killer), the cover letter is rewritten using the critic's suggestions and re-checked once.

**Hallucination guard on ATS:** keyword coverage is computed deterministically with regex
in Python, then handed to the LLM as ground truth. The model can't invent keyword matches.

---

## Quick start

```bash
git clone <this repo> && cd multi-agent-job-engine
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # add your API key + base URL
```

### Run the smoke test (no API calls)

```bash
python -m tests.test_pipeline_smoke
python -m tests.test_schemas
```

### CLI

```bash
# Single JD
python cli.py --jd examples/sample_jd.txt --resume examples/sample_resume.txt -o out.json

# Or fetch JD from URL
python cli.py --jd https://company.com/careers/da-junior --resume my_resume.pdf

# Batch (one JD URL per line in jds.txt)
python cli.py --batch jds.txt --resume my_resume.pdf --max-concurrent 3 -o batch.json
```

### REST API

```bash
uvicorn api.main:app --reload
# POST /run        — single application
# POST /batch      — N JDs, returns job_id
# GET  /batch/{id} — poll status
# GET  /health
```

### Streamlit demo

```bash
streamlit run ui/app.py
```

---

## Project layout

```
multi-agent-job-engine/
├── agents/              # 7 specialized agents (one file each)
├── core/
│   ├── config.py        # env-based settings
│   ├── llm.py           # async OpenAI-compat client + structured-output helper
│   ├── schemas.py       # all Pydantic models passed between agents
│   ├── io.py            # PDF/DOCX/URL ingestion
│   └── orchestrator.py  # the long-chain pipeline + batch runner
├── api/main.py          # FastAPI service
├── ui/app.py            # Streamlit demo
├── cli.py               # command-line entry
├── examples/            # sample JD + resume (Indonesian DA job)
└── tests/               # smoke + schema tests (no LLM cost)
```

---

## Design notes

- **No framework lock-in.** Pure asyncio + Pydantic. No LangChain, no CrewAI, no LangGraph.
  Easier to debug, no version churn, ~700 LOC total.
- **Structured outputs everywhere.** Every agent returns a Pydantic model. The LLM client
  retries with a repair prompt if validation fails. Downstream agents get types, not strings.
- **Per-agent model overrides.** Use a small/cheap model for parsing, a large one for the
  critic and cover letter. Set `MODEL_CRITIC` and `MODEL_COVER_LETTER` independently.
- **Hallucination-safe ATS scoring.** Coverage % is computed in Python. The LLM only judges
  formatting and qualitative score weighting.
- **Bounded-concurrency batching.** `run_batch()` runs N applications in parallel via
  semaphore. Default 3 concurrent to respect provider rate limits.
- **Reflection without infinite loops.** Critic retries exactly once on high-severity findings.
  No runaway costs.

---

## Stack

Python 3.10+, asyncio, Pydantic v2, OpenAI Python SDK (works with any OpenAI-compatible
endpoint: OpenAI, OpenRouter, vLLM, Together, Groq), FastAPI, Streamlit, pypdf, python-docx,
httpx, BeautifulSoup, tenacity.

## License

MIT.
