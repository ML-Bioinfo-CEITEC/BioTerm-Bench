# Survey of public bioinformatics courses

`courses.csv` lists university (and a few institute) bioinformatics courses with
public landing pages, collected 2026-12-01 by web search. It is the input to the
next step: checking which courses publish homework or exercises that could
seed new BioTerm-Bench tasks.

Columns:

- `id`: short slug, stable key for later steps
- `course_name`, `course_code`, `institution`, `country`, `institution_type`
- `level`: UG / G / workshop / MOOC / textbook
- `edition`: most recent year or edition visible on the page
- `landing_url`, `materials_url` (repo or materials page, when separate)
- `materials_public`: yes / partial (some behind an LMS) / no / unknown
- `format`, `topics`: from the landing page
- `license`: exactly as stated; "none stated" means no license on the pages read,
  which legally means all rights reserved
- `license_source`: where on the page or repo the license was found
- `license_check`: "page checked <date>" (page fetched), "search snippet only",
  or "not checked" (page refused automated fetch, or not opened)
- `derivation`: `proceed` or `skip`. Only courses whose license was verified on
  the page and allows derivatives proceed (CC BY, CC BY-SA, CC BY-NC-SA, CC0,
  MIT, GPL). No license, an unverified license, or ND → `skip`.
- `derivation_reason`: why, including conditions a derived task must meet
  (e.g. NC-SA: non-commercial and shared under the same license)
- `cli_relevance`: subjective estimate of how close the course is to terminal
  bioinformatics work (high / medium / low); a prioritisation hint, not a fact
- `homework` (checked 2026-12-01 from the landing page and 1–2 linked pages):
  - `public`: graded assignments / problem sets whose statements are readable
  - `exercises-only`: no graded homework, but hands-on exercises inside lessons
    (typical for workshops)
  - `restricted`: homework exists but sits behind an LMS or login
  - `none found`, or `unknown` (page refused automated fetch or rendered empty)
- `homework_url`: most direct link to the homework or exercise list
- `homework_count`, `homework_type` (programming / command-line / mixed / ?),
  `solutions_public`, `data_provided`: `?` means not visible on the pages read
- `homework_notes`
- `notes`

## `homeworks.csv`

All homework of the `proceed` courses in one file, one row per homework,
problem set, lab or workshop practical. `course_id` joins to `courses.csv`
(`id`); `(course_id, item_id)` is unique. Columns: `item_id`, `title`, `kind`, `url`, `source_format`,
`topic`, `knowledge_tested`, `tools`, `languages`, `input_data`,
`solutions_public`, `cli_suitable` (could it be done in a terminal and checked
from output files: yes / partial / no), `notes`. Descriptions are summaries, not
copies of the problem text. `unimelb-comp90016` has no rows: its assessments
are only on the university LMS.

Courses whose homework is behind an LMS (Canvas, Moodle, IS MU) are kept because
older editions or instructor pages sometimes publish the same material.
