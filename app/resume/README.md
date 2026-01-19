# Resume Files

This directory contains LaTeX resume files:

## Files

- **`resume.template.tex`** - Template file with section markers. Copy this to create your own resume.
- **`og-version.tex`** - Your stable base resume (gitignored - not tracked)
- **`resume.tex`** - Generated output resume (gitignored - not tracked)

## Setup

1. Copy `resume.template.tex` to `og-version.tex`
2. Fill in your personal information
3. The app will read from `og-version.tex` and write customized output to `resume.tex`

## Section Markers

The app uses these markers to identify editable sections:

```latex
% === SUMMARY START ===
Your summary here
% === SUMMARY END ===

% === SKILLS START ===
Your skills here  
% === SKILLS END ===

% === EXPERIENCE START ===
Your experience here
% === EXPERIENCE END ===

% === PROJECTS START ===
Your projects here
% === PROJECTS END ===
```

Make sure these markers are present in your `og-version.tex` file.
