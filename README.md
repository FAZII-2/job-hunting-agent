# Job-Hunting Agent

An AI-powered job-hunting assistant built with Python, an LLM,
and six callable tools.

It searches job opportunities, evaluates profile relevance,
drafts honest application letters, validates them, and saves
applications locally.

**It never submits applications or contacts employers.**

## Architecture

The project follows a tool-calling agent architecture:

User Request
    |
    v
LLM Planner
    |
    v
Read Profile
    |
    v
Search Jobs (maximum 2 searches)
    |
    v
Retrieve Job Details
    |
    v
Evaluate Job Match
    |
    v
Generate Application
    |
    v
Validate Application
    |
    v
Save Draft
    |
    v
Final Report

Python executes the tools. The LLM decides which tool to request.

## Project Structure

| File | Purpose |
|---|---|
| agent.py | LLM connection, orchestration and tool loop |
| tools.py | Six tools and their execution logic |
| profile.md | User education, skills, projects and interests |
| .env.example | Example API configuration |
| .env | Private API configuration |
| pyproject.toml | Project dependencies and metadata |
| uv.lock | Locked dependency versions |
| applications/ | Local application drafts and tracker |

## Available Tools

### 1. read_profile

Reads the user's profile.

The agent must call this before searching.

### 2. search_jobs

Searches Himalayas job listings filtered for Pakistan.

Features:
- Maximum two searches per run.
- Up to six results per query.
- Network error handling.
- Focused keyword searches.

### 3. get_job_details

Retrieves additional information from a Himalayas listing.

It only accepts HTTPS URLs on the Himalayas domain.

Page extraction may be incomplete. The original job
advertisement must be checked before applying.

### 4. evaluate_job_match

Calculates an explainable heuristic score out of 100.

| Factor | Maximum points |
|---|---:|
| Profile skill overlap | 40 |
| Career interest overlap | 25 |
| Seniority | 20 |
| Location evidence | 15 |
| Total | 100 |

The score is a screening aid, not a hiring probability.
Keyword overlap does not prove proficiency or eligibility.

### 5. validate_application

Checks:
- Maximum 150 words.
- Company name.
- Exact job title.
- Potentially unsupported skill claims.

Warnings require human review. The validator is not
a complete fact checker.

### 6. save_application

Saves a validated letter in applications/ and adds
a record to tracker.csv.

Features:
- Duplicate file protection.
- CSV tracking.
- Local storage.
- No automatic submission.

## Setup

### Requirements

- Python
- Git
- uv
- OpenRouter API key

### Clone the repository

```bash
git clone https://github.com/FAZII-2/job-hunting-agent.git
cd job-hunting-agent
```

### Configure environment

```powershell
Copy-Item .env.example .env
```

Add your API configuration to `.env`.

Required variables:

```env
API_KEY=your_api_key
BASE_URL=your_api_base_url
MODEL=your_model_name
```

Keep the instructor's supplied model configuration.

Never commit `.env` or expose API credentials.

### Install dependencies

```bash
uv sync
```

uv reads dependencies from pyproject.toml
and resolves versions using uv.lock.

### Configure your profile

Edit profile.md.

Include:
- Education
- Technical skills
- Projects
- Experience
- Career interests
- Preferred job types

Only include accurate information.

## Run the Agent

Default execution:

```bash
uv run agent.py
```

Custom request:

```bash
uv run agent.py "Find a Python internship matching my profile."
```

## Reliability and Efficiency

The agent includes:

- Maximum eight model requests.
- Maximum six tool executions.
- Maximum two job searches.
- Request timeouts.
- Disabled automatic SDK retries.
- Tool argument validation.
- Error handling.
- Duplicate application protection.
- Local fallback reporting.

These limits reduce unnecessary API usage but do not
guarantee that every run completes every stage.

## Application Storage

Generated drafts are stored locally:

```text
applications/
    company-job-title.md
    tracker.csv
```

The tracker contains:

- Date
- Company
- Job title
- Job URL
- Application status

Applications are drafts only. Nothing is sent.

## Security

The repository should exclude:

```gitignore
.env
.venv/
__pycache__/
applications/
*.pyc
```

Never publish API keys, passwords, personal contact details
or private application records.

## Limitations

1. Job availability can change.
2. Search results may be incomplete.
3. Webpage extraction can miss important requirements.
4. Match scoring uses keyword-based heuristics.
5. Skill matching cannot establish actual proficiency.
6. The LLM may produce inaccurate statements.
7. Human review is required before using an application.

## Future Improvements

- Automated unit and integration tests.
- Better semantic job matching.
- Structured job-description parsing.
- Persistent job-search history.
- More reliable application validation.
- Human approval before saving.
- Monitoring and evaluation of agent performance.

## Assignment

This project demonstrates:

- LLM tool calling.
- Agent orchestration.
- Python function execution.
- External API integration.
- Profile-based decision making.
- Application generation.
- Error handling and execution limits.

The final goal is to demonstrate a useful agent that
uses tools to complete a multi-step task rather than
only generating a conversational response.