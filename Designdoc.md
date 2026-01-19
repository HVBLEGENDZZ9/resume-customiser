Below is a **clean, implementation-ready design document** written in a way you can hand directly to a coding agent. It incorporates *all* prior recommendations: safe LaTeX editing, two-pass GPT usage, structured diffs, validation, and cost control. There is no hand-waving—every component has a clear contract.

---

# **Design Document: ResumeGPT LaTeX Editor**

## 1. Overview

### 1.1 Purpose

ResumeGPT LaTeX Editor is a **locally hosted FastAPI application** that automatically tailors a LaTeX resume to a given job description using an OpenAI GPT model. The system identifies gaps between the resume and job description, then **safely applies targeted edits** only to approved sections of the LaTeX file.

### 1.2 Goals

* Improve resume alignment with job descriptions
* Preserve LaTeX formatting and compile safety
* Make precise, auditable edits (no full rewrites)
* Keep OpenAI usage low-cost and deterministic
* Enable rapid iteration for job applications

### 1.3 Non-Goals

* No cloud hosting
* No multi-user support
* No resume design/layout changes
* No factual invention beyond existing experience

---

## 2. High-Level Architecture

```
┌────────────┐
│  Frontend  │
│  (Local)   │
└─────┬──────┘
      │ Job Description
┌─────▼──────┐
│  FastAPI   │
│  Backend   │
└─────┬──────┘
      │
┌─────▼──────────────────────────────┐
│ Resume Processing Pipeline          │
│                                      │
│ 1. Load LaTeX Resume                 │
│ 2. Parse Editable Sections           │
│ 3. GPT Pass 1: Gap Analysis          │
│ 4. GPT Pass 2: Structured Rewrites   │
│ 5. Validate LaTeX Changes            │
│ 6. Apply Patches                     │
│ 7. Save Updated Resume               │
└──────────────────────────────────────┘
```

---

## 3. User Flow

1. User starts application (`uvicorn main:app`)
2. App available at `127.0.0.1:8000`
3. User enters job description in frontend
4. Backend loads local LaTeX resume
5. GPT analyzes resume vs job description
6. GPT returns **section-specific diffs**
7. Backend validates and applies changes
8. Updated `.tex` file is written to disk

---

## 4. Technology Stack

### Backend

* **Python 3.11+**
* **FastAPI**
* **Pydantic**
* **OpenAI Python SDK**

### Frontend

* Minimal HTML + JS (or optional React)
* Single textarea input

### External

* OpenAI GPT-4.1-mini or GPT-4o-mini
* Optional: `pdflatex` for validation

---

## 5. Resume Structure Contract (Mandatory)

The resume **must contain explicit section markers**:

```latex
% === SUMMARY START ===
...
% === SUMMARY END ===

% === SKILLS START ===
...
% === SKILLS END ===

% === EXPERIENCE START ===
...
% === EXPERIENCE END ===

% === PROJECTS START ===
...
% === PROJECTS END ===
```

Only content between these markers may be edited.

---

## 6. Backend Component Design

### 6.1 Directory Structure

```
app/
├── main.py
├── api/
│   └── routes.py
├── services/
│   ├── resume_loader.py
│   ├── latex_parser.py
│   ├── gpt_client.py
│   ├── gap_analyzer.py
│   ├── rewrite_engine.py
│   ├── patch_applier.py
│   └── validator.py
├── prompts/
│   ├── gap_analysis.txt
│   └── rewrite_sections.txt
├── resume/
│   └── resume.tex
└── config.py
```

---

## 7. Module Specifications

---

### 7.1 Resume Loader

**File:** `resume_loader.py`

**Responsibilities**

* Load LaTeX resume from disk
* Preserve original formatting

**Interface**

```python
def load_resume(path: str) -> str
def save_resume(path: str, content: str) -> None
```

---

### 7.2 LaTeX Parser

**File:** `latex_parser.py`

**Responsibilities**

* Extract editable sections
* Return section text + byte offsets
* Reinsert modified sections later

**Output Structure**

```python
{
  "summary": SectionData,
  "skills": SectionData,
  "experience": SectionData,
  "projects": SectionData
}
```

---

### 7.3 GPT Client

**File:** `gpt_client.py`

**Responsibilities**

* Handle OpenAI API calls
* Enforce model + temperature
* Retry on transient failures

**Model Settings**

* Model: `gpt-4.1-mini` or `gpt-4o-mini`
* Temperature: `0.2`
* Max tokens: bounded per pass

---

## 8. Two-Pass GPT Strategy

---

### 8.1 Pass 1 — Gap Analysis

**File:** `gap_analyzer.py`

**Input**

* Job description
* Extracted resume sections

**Output (JSON)**

```json
{
  "missing_skills": ["Docker", "AWS"],
  "weak_bullets": {
    "experience": ["Built APIs"],
    "projects": []
  },
  "summary_gaps": ["cloud experience"]
}
```

**Rules**

* No rewriting
* No LaTeX output
* No hallucinated experience

---

### 8.2 Pass 2 — Section Rewrite

**File:** `rewrite_engine.py`

**Input**

* Gap analysis JSON
* Original section text

**Output (STRICT JSON PATCH FORMAT)**

```json
{
  "skills": {
    "replace": "\\item Python, SQL",
    "with": "\\item Python, SQL, Docker, AWS"
  },
  "experience": [
    {
      "original": "\\item Built REST APIs",
      "updated": "\\item Built RESTful APIs using FastAPI and Docker, reducing latency by 25\\%"
    }
  ]
}
```

**Hard Constraints**

* Only replace existing bullets
* No new roles, companies, or claims
* Preserve LaTeX syntax
* No prose or explanations

---

## 9. Patch Application

**File:** `patch_applier.py`

**Responsibilities**

* Exact string matching
* Apply replacements safely
* Fail if original text not found

---

## 10. Validation Layer

**File:** `validator.py`

### Checks

* Balanced `{}` and `[]`
* Same number of `\item` per section
* No new LaTeX packages
* Optional `pdflatex` compile

### Failure Behavior

* Abort write
* Return error to frontend
* Preserve original resume

---

## 11. API Design

### Endpoint: `POST /generate`

**Request**

```json
{
  "job_description": "..."
}
```

**Response**

```json
{
  "status": "success",
  "modified_sections": ["skills", "experience"]
}
```

---

## 12. Frontend Specification

### UI Elements

* Job description textarea
* Submit button
* Status display

### Optional Enhancements

* Diff preview
* Toggle per section

---

## 13. Cost Controls

* Section-only prompting
* Two short GPT calls per run
* Low-temperature generation
* Model tier capped

**Estimated cost:**
~$0.02 per resume update

---

## 14. Safety & Quality Guarantees

| Risk                    | Mitigation            |
| ----------------------- | --------------------- |
| Broken LaTeX            | Validation + patching |
| Hallucinated experience | Prompt constraints    |
| Overwriting resume      | Diff-only writes      |
| Formatting drift        | Marker-based edits    |

---

## 15. Future Enhancements (Out of Scope)

* ATS score estimation
* Multi-resume profiles
* Keyword heatmaps
* Job-specific resume versions
* CI-style resume linting

---

## 16. Success Criteria

* Resume compiles without error
* Only approved sections modified
* Job-specific keyword alignment improves
* Changes are explainable and reversible

---

## 17. Final Notes for Coding Agent

* **Never allow full resume rewrites**
* **Never trust GPT output blindly**
* **Fail safely**
* **Preserve user control**

