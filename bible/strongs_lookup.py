#!/usr/bin/env python3
"""Look up a Strong's number, or the Strong's tag on a KJV word in one verse.

Usage:
  python3 bible/strongs_lookup.py --number H7549
  python3 bible/strongs_lookup.py Genesis 1:6 firmament
  python3 bible/strongs_lookup.py "Luke 2:7" clothes

Reads the saved dictionaries and tagged KJV under bible/data/strongs/.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import word_help  # noqa: E402


def main(argv):
    if len(argv) == 2 and argv[0] == "--number":
        info = word_help.dictionary_entry(argv[1])
        print(info["strongs"])
        print(info["lemma"])
        print(info["translit"])
        print(info["definition"])
        return
    if len(argv) < 3:
        sys.exit(__doc__)
    word = argv[-1]
    ref = " ".join(argv[:-1])
    found = word_help.tagged_numbers(ref, word)
    if found is None:
        sys.exit(f"no tagged text for {ref}")
    if not found:
        sys.exit(f"'{word}' is not a tagged word in {ref}")
    print(f"{ref}: {word}")
    for group in found:
        nums = ", ".join(group) if group else "(untagged)"
        print("  tagged", nums)
        for n in group:
            info = word_help.dictionary_entry(n)
            print(f"  {info['strongs']} {info['lemma']} {info['translit']}")
            print(f"  {info['definition']}")


if __name__ == "__main__":
    main(sys.argv[1:])
