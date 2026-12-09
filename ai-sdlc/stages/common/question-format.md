# Question Format

## Rule: Never ask questions in chat

ALL questions to the user go in a dedicated question file, never inline in chat.

## File naming

`sdlc-docs/state/workflows/<workflow-id>/<phase>/{stage-name}-questions.md` — e.g. `requirements-questions.md`,
`user-stories-questions.md`, `technical-design-questions.md`.

## Question structure

```markdown
## Question [N]
[Clear, specific question]

A) [First meaningful option]
B) [Second meaningful option]
[... as many meaningful options as make sense ...]
X) Other (please describe after [Answer]: tag below)

[Answer]:
```

Rules:
- "Other" is MANDATORY as the LAST option on every question.
- Only include meaningful, mutually exclusive options. Do not invent options to
  fill slots. Minimum 2 meaningful options + Other.

## Workflow

1. Create the question file.
2. Tell the user: the file name, how many questions, and that they answer by
   filling the letter after each `[Answer]:` tag (choosing Other to describe a
   custom answer). Ask them to say when done.
3. Wait. Do not proceed until the user confirms completion.
4. Read the file, extract answers, validate completeness.

## Validation

- **Missing answer**: ask the user to complete the empty `[Answer]:` tag(s).
- **Invalid answer**: ask for a valid letter choice.
- **Explanation instead of a letter**: ask for the letter, or Other + description.

## Contradiction / ambiguity detection

After reading answers, check for logically inconsistent or unclear responses
(e.g. "bug fix" scope but "system-wide" impact; "low risk" but "breaking
changes"). If found:

1. Create `sdlc-docs/state/workflows/<workflow-id>/<phase>/{stage-name}-clarification-questions.md`.
2. State the specific contradiction/ambiguity and which questions conflict.
3. Ask targeted multiple-choice questions to resolve it.
4. Wait, re-validate, and only proceed once resolved.
