# exam-work/ — write ALL your exam answers here

Why: your answers stay in one clean folder, separate from lab material.
If you need to zip/submit at the end, this folder is everything.

## Conventions (decide BEFORE the exam starts)
- `q1.sql`, `q2.sql`, ... one file per SQL question (Ctrl+N, paste pattern from kit, rename, save as qN.sql)
- `qN.py` for Python/app questions (copy the matching template from `exam-kit/1_templates/python_db.py` first)
- `exam.db` = the test's own database (build it with task "exam: build fresh db from schema", or `newdb.sh`)
- Copy any starter code they hand out into this folder before touching it — never edit originals elsewhere.

## The 10-second loop
1. Open/create the file for your current question
2. Paste the matching pattern from `exam-kit/1_templates/sql_patterns.sql`, rename tables
3. `Ctrl+Shift+B` → type the db path → see output in the terminal below
4. Rows look sane? → next question
