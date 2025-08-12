import argparse, pathlib, json
from main import generate_lesson

parser = argparse.ArgumentParser(description="Generate a mini lesson pack from notes.")
parser.add_argument("--topic", required=True)
parser.add_argument("--src", help="Path to .txt/.md; if omitted, use --text")
parser.add_argument("--text", help="Raw text input if no file is provided")
parser.add_argument("--audience", default="Undergraduate", help="High school | Undergraduate | Graduate")
parser.add_argument("--mode", choices=["strict","enriched"], default="strict")
parser.add_argument("--min_words_for_enriched", type=int, default=150)

args = parser.parse_args()
if not args.src and not args.text:
    parser.error("Provide --src or --text")

source = pathlib.Path(args.src).read_text() if args.src else args.text

result = generate_lesson(
    topic=args.topic,
    source=source,
    audience=args.audience,
    mode=args.mode,
    min_words_for_enriched=args.min_words_for_enriched
)

out_name = args.topic.replace(" ", "_") + ".json"
with open(out_name, "w") as f:
    json.dump(result, f, indent=2)
print(f"✅ Wrote {out_name}")
