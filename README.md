# ResumeGPT LaTeX Editor

🚀 **Automatically tailor your LaTeX resume to any job description using GPT**

A locally hosted FastAPI application that intelligently analyzes your resume against a job description and makes targeted, safe edits to improve alignment—all while preserving LaTeX formatting.

![ResumeGPT Screenshot](https://via.placeholder.com/800x400?text=ResumeGPT+LaTeX+Editor)

## ✨ Features

- **Two-Pass GPT Strategy**: Gap analysis first, then targeted rewrites
- **Safe LaTeX Editing**: Uses section markers to edit only approved content
- **Validation Layer**: Ensures LaTeX compiles correctly before saving
- **Automatic Backups**: Never lose your original resume
- **Preview Mode**: See proposed changes before applying them
- **Beautiful UI**: Modern, responsive frontend with real-time feedback

## 🏗️ Architecture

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

## 📋 Prerequisites

- Python 3.11+
- OpenAI API key
- (Optional) pdflatex for compilation validation

## 🚀 Quick Start

### 1. Clone and Install

```bash
cd resume-customiser
pip install -r requirements.txt
```

### 2. Set Environment Variables

```bash
export OPENAI_API_KEY="your-api-key-here"
export OPENAI_MODEL="gpt-4o-mini"  # or gpt-4.1-mini
```

### 3. Prepare Your Resume

Your LaTeX resume must include section markers:

```latex
% === SUMMARY START ===
Your summary here...
% === SUMMARY END ===

% === SKILLS START ===
Your skills here...
% === SKILLS END ===

% === EXPERIENCE START ===
Your experience here...
% === EXPERIENCE END ===

% === PROJECTS START ===
Your projects here...
% === PROJECTS END ===
```

Place your resume at `app/resume/resume.tex` or specify a custom path via the API.

### 4. Run the Application

```bash
uvicorn app.main:app --reload
```

Visit `http://127.0.0.1:8000` in your browser.

## 📡 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/status` | GET | Check resume status and validation |
| `/api/preview` | POST | Preview proposed changes |
| `/api/generate` | POST | Generate and apply improvements |
| `/api/restore` | POST | Restore from backup |
| `/api/sections` | GET | View current resume sections |

### Example: Generate Request

```bash
curl -X POST http://127.0.0.1:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "job_description": "We are looking for a Senior Backend Engineer with experience in Python, FastAPI, Docker, and AWS. The ideal candidate will have experience building scalable microservices..."
  }'
```

## 🔒 Safety Guarantees

| Risk | Mitigation |
|------|------------|
| Broken LaTeX | Validation + patching |
| Hallucinated experience | Prompt constraints |
| Overwriting resume | Diff-only writes + backups |
| Formatting drift | Marker-based edits |

## 💰 Cost Efficiency

- **~$0.02 per resume update**
- Section-only prompting (minimal tokens)
- Two short GPT calls per run
- Low-temperature generation

## 📁 Project Structure

```
resume-customiser/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── api/
│   │   └── routes.py        # API endpoints
│   ├── services/
│   │   ├── resume_loader.py # File I/O operations
│   │   ├── latex_parser.py  # Section extraction
│   │   ├── gpt_client.py    # OpenAI API client
│   │   ├── gap_analyzer.py  # Pass 1: Gap analysis
│   │   ├── rewrite_engine.py# Pass 2: Generate rewrites
│   │   ├── patch_applier.py # Apply text patches
│   │   └── validator.py     # LaTeX validation
│   ├── prompts/
│   │   ├── gap_analysis.txt
│   │   └── rewrite_sections.txt
│   └── resume/
│       └── resume.tex       # Your LaTeX resume
├── static/
│   ├── index.html           # Frontend UI
│   ├── styles.css           # Premium styling
│   └── app.js               # Frontend logic
├── requirements.txt
└── README.md
```

## 🎨 Customization

### Using Custom Prompts

Edit the prompt files in `app/prompts/` to customize GPT behavior:

- `gap_analysis.txt`: Controls how gaps are identified
- `rewrite_sections.txt`: Controls how rewrites are generated

### Adding New Sections

1. Add markers to your LaTeX resume:
   ```latex
   % === CERTIFICATIONS START ===
   ...
   % === CERTIFICATIONS END ===
   ```

2. Update `app/config.py`:
   ```python
   SECTION_MARKERS = {
       ...
       "certifications": ("% === CERTIFICATIONS START ===", "% === CERTIFICATIONS END ==="),
   }
   ```

## 🐛 Troubleshooting

### "Resume file not found"
Ensure your resume is at `app/resume/resume.tex` or specify a custom path.

### "Section markers not found"
Add the required section markers to your LaTeX resume.

### "LaTeX validation failed"
Check for unbalanced braces or brackets in the generated content.

## 📝 License

MIT License - feel free to use and modify for your needs.

## 🙏 Acknowledgments

Built with ❤️ using FastAPI, OpenAI GPT, and modern web technologies.
