# BandSmith – AI-Assisted Question Generation (Admin Only)

This document describes how BandSmith uses an AI model (e.g. OpenAI Responses API)
to assist **admins** in generating new IELTS Speaking questions for the question bank.

Important:

- AI is used **only for content creation on the admin side**.
- During a test, learners **never** get questions directly from GPT.
- Runtime questions always come from `BankItem` rows with `status = "APPROVED"`.

This design intentionally avoids:

- Vector databases
- Embedding-based near-duplicate detection
- Any live question generation during learner sessions

---

## 1. Goals & Non-Goals

### Goals

- Help admins quickly generate **diverse** questions for:
  - Part 1 (short, personal questions)
  - Part 2 (cue cards / long-turn prompts)
  - Part 3 (discussion / opinion questions)
- Keep admins fully in control:
  - AI suggestions are stored as `DRAFT` bank items
  - Admin reviews/edits/removes items before they go live
- Keep the implementation simple and FYP-friendly:
  - Use **prompt design** and **temperature** to encourage diversity
  - No embeddings or near-duplicate scoring
  - Reuse the existing `BankItem` model and admin tools

### Non-Goals

- No automatic semantic duplicate detection in v2.0
- No live GPT calls in the learner’s speaking flow
- No complex content moderation system (only basic topic filters + manual review)

---

## 2. High-Level Workflow

1. **Admin opens question generator UI** (or an admin-only action).

2. Admin specifies generation parameters, e.g.:

   - `part`: `1`, `2`, or `3`
   - `topic` (optional string, e.g. `"travel"`, `"education"`)
   - `count`: how many items to generate (e.g. 5–10)
   - `creativity_level` or `temperature` preset:
     - e.g. `"safe"` → `temperature = 0.3`
     - e.g. `"balanced"` → `temperature = 0.7`
     - e.g. `"creative"` → `temperature = 0.9`

3. Backend constructs a **structured prompt** for the AI model:

   - Explains:
     - IELTS part type (1/2/3) and style
     - Desired topic and variation
     - Banned topics / taboo areas
     - Required JSON schema for output
   - Sets `temperature` according to the chosen creativity level.

4. AI returns a JSON document with a list of question items for the requested part.

5. Backend parses the JSON and creates **new `BankItem` rows** with:

   - `type`:
     - `PART1` for part 1
     - `PART2` for part 2
     - `PART3` for part 3
   - `topic`:
     - either from the input topic or from the generated item
   - `text`:
     - Part 1 & 3: the question text
     - Part 2: the cue card (question + bullet points in one markdown-formatted string)
   - `status = "DRAFT"`
   - Optional metadata (see section 3.2)

6. Admin reviews/edit questions via the existing `/admin/banks` interface:

   - Delete low-quality or inappropriate questions
   - Edit wording as needed
   - When satisfied, set `status = "APPROVED"`

7. During learner sessions, question selection logic **only uses**:

   - `BankItem` records where `status = "APPROVED"`

No learner-facing behaviour is changed by this module.

---

## 3. Data Model Impact

This module **reuses** the existing `BankItem` model from the main SPEC:

- `BankItem` fields (from SPEC v2.0):
  - `id`
  - `topic` (FK or string, depending on implementation)
  - `type` (`PART1` | `PART2` | `PART3`)
  - `status` (`DRAFT` | `APPROVED` | `ARCHIVED`)
  - `text` (question text or cue card text)
  - `created_at`, `updated_at`

### 3.1. Required

To support AI generation, the only **required** behaviour is:

- New bank items created by the generator must be:
  - `status = "DRAFT"`
  - `type` correctly set (`PART1`/`2`/`3`)
  - `text` correctly populated
  - Linked to a `topic` if provided

Runtime logic must continue to filter by:

- `status = "APPROVED"`

### 3.2. Optional metadata (nice to have)

Optionally, we may add simple metadata for traceability:

- On `BankItem`:
  - `generated_by` – e.g. `"AI"` or `"HUMAN"` (nullable)
  - `generation_batch_id` – string/UUID to group items generated together (nullable)

or

- A separate `GenerationRequest` model (optional):

  - `id`
  - `part` (`1`, `2`, `3`)
  - `topic` (string, optional)
  - `count`
  - `temperature`
  - `status` (`PENDING`, `COMPLETED`, `FAILED`)
  - `created_by` (Admin user)
  - `created_at`
  - `raw_prompt` (optional, TextField)
  - `raw_response` (optional, TextField)

This is **not required** for v2.0, but can simplify debugging and FYP documentation.

---

## 4. AI JSON Output Schemas

The generator will ask AI to output **strict JSON** with an `items` array.

The **backend is responsible** for mapping these items into `BankItem` objects.

### 4.1. Part 1 – Short personal questions

Expected JSON shape:

```json
{
  "items": [
    {
      "topic": "travel",
      "question": "Do you prefer travelling alone or with others?"
    }
  ]
}
topic:

Optional; if omitted, backend can default to the input topic or a generic topic.

question:

A single IELTS Part 1 style question, short and personal.

Mapping to BankItem:

type = "PART1"

topic:

Use the item’s topic if provided; otherwise, use the admin-provided topic or a default.

text = question

status = "DRAFT"

4.2. Part 2 – Cue card (long turn)
Expected JSON shape:

{
  "items": [
    {
      "topic": "a person you admire",
      "question": "Describe a person you admire.",
      "bullet_points": [
        "who this person is",
        "how you know them",
        "what they are like",
        "and explain why you admire this person."
      ]
    }
  ]
}
topic: brief topic label.

question: main cue card title.

bullet_points: 3–5 bullet points.

Mapping to BankItem:

type = "PART2"

topic:

Use topic field if provided.

text:

Combine into a single markdown string, e.g.:

Describe a person you admire.

- who this person is  
- how you know them  
- what they are like  
- and explain why you admire this person.
status = "DRAFT"

The runner UI for Part 2 will later display this text as a cue card.

4.3. Part 3 – Follow-up / opinion questions
Expected JSON shape:

{
  "items": [
    {
      "topic": "education",
      "question": "How important do you think it is for adults to continue learning new skills?"
    }
  ]
}
topic: optional; can reuse Part 2 topic or a broader theme.

question: deeper, more abstract/opinion question.

Mapping to BankItem:

type = "PART3"

topic:

Use item’s topic if present, otherwise fallback to a higher-level topic.

text = question

status = "DRAFT"

5. Prompt & Temperature Behaviour
The backend generator should control temperature and prompt.

5.1. Temperature presets
We can define presets like:

"safe" → temperature = 0.3

More conservative; less variation; fewer strange questions.

"balanced" → temperature = 0.7

Good balance of creativity and safety.

"creative" → temperature = 0.9

More diverse and unusual, may require more admin filtering.

Admin UI can expose these as a simple dropdown or radio buttons.

5.2. Prompt guidelines
Each generation call should:

Explain the IELTS part type:

Part 1: short, personal questions about everyday topics.

Part 2: one cue card per item with bullet points.

Part 3: more abstract and opinion-based questions.

Enforce constraints:

Avoid explicit topics:

e.g. self-harm, hate, explicit sexual content, illegal activities.

Avoid very similar questions in the same batch:

(Instruct the model to vary structure and subtopics.)

Define JSON schema clearly:

Provide the expected JSON schema and an example.

Instruct the AI to return only JSON, no extra text.

Encourage diversity:

Ask for coverage of different subtopics within the given topic, where appropriate (e.g. for “technology”: daily use, education, work, communication, etc.).

6. Admin Review & Approval Flow
Admin review is a mandatory step.

Admin generates a batch of items via the generator.

Backend inserts each item as:

type = "PART1" | "PART2" | "PART3"

status = "DRAFT"

Admin uses existing /admin/banks UI to:

List all DRAFT items (filter by type, topic, generation_batch_id if it exists).

Edit text (and topic if needed).

Delete items that are low-quality or inappropriate.

When satisfied, admin sets status = "APPROVED".

Runtime selection logic (unchanged):

When a learner is taking the test, questions are selected only from:

BankItem where status = "APPROVED" and type matches the part.

7. Runtime Behaviour (Unchanged)
This module does not change runtime flows described in SPEC v2.0:

The runner experience still follows:

APPROVED BankItems → recording → upload → STT → stats → scoring → KB → feedback.

The scoring and feedback pipeline does not depend on whether a question was AI-generated or human-written.

All learner-facing APIs remain the same as defined in API.md v2.0.

AI generation is purely an admin-side content creation helper.

8. Future Enhancements (Beyond v2.0)
Not required for v2.0, but documented as possible future work:

Embeddings-based near-duplicate detection:

Prevent adding questions that are extremely similar to existing ones.

Topic rotation and per-user “recent question” history:

Enforce a 14-day non-repetition window for specific items or topics.

Richer metadata:

Difficulty tags, familiarity level, or frequency of use statistics.

These can be mentioned in the FYP report as planned extensions that were out of scope for the current implementation.

---

Once you drop this into `docs/GENERATION.md` and commit it, we can:

- Write a Cursor prompt that says:  
  “Implement an admin-only AI question generator following `docs/GENERATION.md`,”  
- And let Cursor create:
  - The generator service (GPT call + JSON parsing),
  - The mapping into `BankItem`,
  - An admin entry point (Django admin action or a small DRF endpoint).

When you’ve pasted + committed this file, tell me and we’ll craft that implementation prompt.