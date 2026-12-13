#!/usr/bin/env python3
# Finds lines of a new script that repeat 4+ words in a row from the original transcript.
#   python3 checa.py <transcript.txt or .srt> <script file>
import re, sys

def words(text):
    return re.findall(r"[a-zà-ÿ0-9]+", text.lower())

if len(sys.argv) != 3:
    sys.exit("uso: python3 checa.py <transcricao> <roteiro>")
orig = words(open(sys.argv[1], encoding="utf-8").read())
grams = {tuple(orig[i:i + 4]) for i in range(len(orig) - 3)}
found = 0
for n, line in enumerate(open(sys.argv[2], encoding="utf-8"), 1):
    w = words(line)
    hits = sorted({" ".join(w[i:i + 4]) for i in range(len(w) - 3) if tuple(w[i:i + 4]) in grams})
    if hits:
        found += 1
        print(f"linha {n}: repete o original -> {', '.join(hits)}")
print("ok: nenhuma fala copiada" if not found else f"{found} linha(s) para reescrever")
