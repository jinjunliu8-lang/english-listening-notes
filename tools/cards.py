"""Build a two-field Anki deck from Markdown, or practice locally."""
import argparse
import csv
import io
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "cards.tsv"
PAIR = re.compile(
    r"^\*\*(\d+)\.\*\* (.+)\n\n([^\n]+)\n\n> \*\*(.+?)\*\*　(.+)$",
    re.MULTILINE,
)


def read_lesson(path):
    text = path.read_text(encoding="utf-8")
    title = text.splitlines()[0].removeprefix("# ")
    pairs = PAIR.findall(text)
    if [p[0] for p in pairs] != ["1", "2", "3"]:
        raise ValueError(f"{path}: expected three numbered bilingual pairs")
    for num, english, chinese, term, gloss in pairs:
        mark = f"**{term}**"
        if english.count(mark) != 1 or english.count("**") != 2:
            raise ValueError(f"{path}: check the bold phrase in sentence {num}")
        front = f"{title} · {num}　{english.replace(mark, '_____')}　（{gloss}）"
        back = f"{term}　｜　{english.replace(mark, term)}　｜　{chinese}"
        yield front, back


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="check the committed deck")
    mode.add_argument("--practice", type=int, metavar="N", help="practice N random cards")
    parser.add_argument("--lesson", type=int, help="limit practice to a lesson number")
    args = parser.parse_args()
    paths = sorted((ROOT / "lessons").glob("[0-9][0-9].md"))
    if not paths or [int(p.stem) for p in paths] != list(range(1, len(paths) + 1)):
        parser.error("lesson numbers must start at 01 and be consecutive")
    if args.lesson is not None:
        if args.practice is None or not 1 <= args.lesson <= len(paths):
            parser.error("--lesson requires --practice and a valid lesson number")
        paths = [paths[args.lesson - 1]]
    cards = [card for path in paths for card in read_lesson(path)]
    if args.practice is not None:
        if not 1 <= args.practice <= len(cards):
            parser.error(f"choose between 1 and {len(cards)} cards")
        for front, back in random.sample(cards, args.practice):
            print("\n" + front)
            input("回车看参考表达 ")
            print(back)
        return
    output = io.StringIO()
    csv.writer(output, delimiter="\t", lineterminator="\n").writerows(cards)
    expected = output.getvalue().encode("utf-8")
    if args.check:
        if not DECK.exists() or DECK.read_bytes() != expected:
            parser.error("cards.tsv differs from the lessons. Run python3 tools/cards.py")
    else:
        DECK.write_bytes(expected)
    print(f"{len(paths)} lessons · {len(cards)} cards")


if __name__ == "__main__":
    main()
