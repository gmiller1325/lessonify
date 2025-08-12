import os, json, textwrap
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate

MODEL_NAME = "gpt-4o-mini"  # cheap + solid, as agreed

def _word_count(s: str) -> int:
    return len(s.split())

SYSTEM_INSTRUCTIONS = """
You are an expert instructional designer. You produce a compact, teachable lesson pack.

ALWAYS return STRICT JSON with this schema:
{
  "meta": {
    "mode_requested": "strict|enriched",
    "mode_used": "strict|enriched",
    "auto_notes": "string (empty if none)"
  },
  "video_script": {
    "notes_core": ["short paragraph per cue"],
    "extra_help": ["short paragraph per cue"]
  },
  "slides": {
    "notes_core": [{"title": "string", "bullets": ["..."]}],
    "extra_help": [{"title": "string", "bullets": ["..."]}]
  },
  "quiz": {
    "notes_core": [
      {"q":"string","options":["A","B","C","D"],"answer":"A|B|C|D","rationale":"string"}
    ],
    "extra_help": [
      {"q":"string","options":["A","B","C","D"],"answer":"A|B|C|D","rationale":"string"}
    ]
  },
  "study_sheet": {
    "notes_core": ["bullet"],
    "extra_help": ["bullet"]
  },
  "gaps": ["bullet about missing info or assumptions"]
}

Rules:
- In STRICT mode: Use ONLY the user's source text. Do NOT add background. Leave extra_help arrays EMPTY.
- In ENRICHED mode: Add only generic, widely-taught background to help understanding. All additions MUST go under extra_help sections; do not mix with notes_core.
- Keep everything concise and student-friendly. Avoid jargon unless present in notes.
- Always include at least 1 gap if the source is short or misses definitions.
- Audience level should guide tone and examples.
- Never include explanations or notes outside the JSON. No markdown fences.
"""

PROMPT_TMPL = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_INSTRUCTIONS),
    ("user",
     """Topic: {topic}
Audience: {audience}
Mode requested: {mode_requested}

SOURCE (verbatim):
---
{source}
---

Produce the lesson pack JSON following the schema exactly.
For STRICT: derive only from SOURCE (extra_help must be empty).
For ENRICHED: keep 'notes_core' faithful to SOURCE and put all added background into 'extra_help'.
""")
])

def _get_llm() -> ChatOpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set in Replit secrets.")
    return ChatOpenAI(model=MODEL_NAME, temperature=0.2, api_key=api_key)

def generate_lesson(topic: str, source: str, audience: str = "Undergraduate",
                    mode: str = "strict", min_words_for_enriched: int = 150) -> Dict[str, Any]:
    """
    Returns a dict with the JSON schema described above.
    Auto-fallback: if source is short and mode=='enriched', we switch to strict and note it in meta.auto_notes.
    """
    mode_requested = mode.lower().strip()
    use_mode = mode_requested
    auto_note = ""

    if mode_requested == "enriched" and _word_count(source) < min_words_for_enriched:
        use_mode = "strict"
        auto_note = f"Source too short (<{min_words_for_enriched} words). Auto-switched to STRICT."

    llm = _get_llm()
    msgs = PROMPT_TMPL.format_messages(
        topic=topic,
        audience=audience,
        mode_requested=mode_requested,
        source=source
    )
    raw = llm.invoke(msgs).content

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        cleaned = raw.strip()
        data = {
            "meta": {
                "mode_requested": mode_requested,
                "mode_used": use_mode,
                "auto_notes": f"JSON parse fallback: {str(e)} :: {cleaned[:120]}"
            },
            "video_script": {"notes_core": [], "extra_help": []},
            "slides": {"notes_core": [], "extra_help": []},
            "quiz": {"notes_core": [], "extra_help": []},
            "study_sheet": {"notes_core": [], "extra_help": []},
            "gaps": ["Model returned non-JSON output; please retry."]
        }

    data.setdefault("meta", {})
    data["meta"]["mode_requested"] = mode_requested
    data["meta"]["mode_used"] = use_mode
    prior_note = data["meta"].get("auto_notes", "")
    data["meta"]["auto_notes"] = " | ".join([n for n in [prior_note, auto_note] if n])

    return data

if __name__ == "__main__":
    SOURCE = textwrap.dedent("""
    - The derivative of a constant is 0
    - The derivative of 5x is 5
    - The answer if f'(x) = 5
    """).strip()

    result = generate_lesson(
        topic="Derivative of f(x) = 5x + 20",
        source=SOURCE,
        audience="High school",
        mode="enriched"  # try "strict" and "enriched"
    )
    with open("lesson.json", "w") as f:
        json.dump(result, f, indent=2)

    print("✅ lesson.json written. meta:", result.get("meta", {}))
