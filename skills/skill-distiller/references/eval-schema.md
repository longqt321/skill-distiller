# Skill Evaluation Schema (`evals/evals.json`)

Every non-trivial skill should ship an `evals/evals.json` file to test both **activation accuracy** (3-axis triggers) and **execution quality** (functional assertions).

## Schema

```json
{
  "skill": "<skill-name>",
  "triggers": {
    "obvious": [
      "Direct prompt naming the workflow or skill"
    ],
    "paraphrased": [
      "Indirect prompt expressing the same user intent in different words"
    ],
    "negative": [
      "Adjacent or unrelated prompt that must NOT activate this skill"
    ]
  },
  "functional": [
    {
      "prompt": "Realistic end-to-end user request",
      "assertions": [
        "Observable behavior or command output that must hold",
        "Safety gate or verification step that must be respected"
      ]
    }
  ]
}
```

## Validation Rules (Enforced by `validate_skill.py`)

1. `skill` must match `SKILL.md`'s frontmatter `name`.
2. `triggers.obvious`, `triggers.paraphrased`, and `triggers.negative` must each be a non-empty list of non-empty strings.
3. `functional` (optional, recommended) must be a list of objects, each with a non-empty `prompt` string and a non-empty `assertions` list of strings.
