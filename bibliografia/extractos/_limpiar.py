#!/usr/bin/env python3
"""Une fragmentos de palabra partidos por la extracción del PDF (p.ej. 'tiem po'->'tiempo').
Conservador: solo une si el resultado es palabra valida en espanol y los fragmentos sueltos
no forman ambos palabra valida. Saltea lineas con '=' (formulas). Deja backup .bak."""
import re, subprocess, sys, glob, os

FILES = sorted(glob.glob(os.path.join(os.path.dirname(__file__), "0*.txt")))
WORD_RE = re.compile(r"^([^\wÁÉÍÓÚÜÑáéíóúüñ]*)([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)([^\wÁÉÍÓÚÜÑáéíóúüñ]*)$")

def classify(words):
    """Devuelve set de palabras VALIDAS (aceptadas por es_ES o es_AR)."""
    words = sorted(words)
    blob = "\n".join(words) + "\n"
    invalid_sets = []
    for dic in ("es_ES", "es_AR"):
        out = subprocess.run(["hunspell", "-d", dic, "-l"], input=blob,
                             capture_output=True, text=True).stdout
        invalid_sets.append(set(out.split()))
    invalid_both = invalid_sets[0] & invalid_sets[1]   # invalido solo si ambos lo rechazan
    return {w for w in words if w not in invalid_both}

def split_tok(t):
    m = WORD_RE.match(t)
    if not m:
        return None
    return m.group(1), m.group(2), m.group(3)  # pre, core, post

# 1) Recolectar cores y candidatos de union de todo el corpus
all_candidates = set()
for fn in FILES:
    for line in open(fn, encoding="utf-8"):
        if "=" in line:
            continue
        toks = line.split(" ")
        parsed = [split_tok(t) for t in toks]
        for i, p in enumerate(parsed):
            if not p:
                continue
            all_candidates.add(p[1])
            # candidato de union con el siguiente (y el de tres)
            j = i + 1
            acc = p[1]
            if p[2] == "":  # A no tiene puntuacion final
                while j < len(parsed) and parsed[j]:
                    npre, ncore, npost = parsed[j]
                    if npre != "" or not ncore[:1].islower():
                        break
                    acc = acc + ncore
                    all_candidates.add(acc)
                    if npost != "":
                        break
                    j += 1

valid = classify(all_candidates)

def is_valid(w):
    return w in valid

# 2) Reprocesar y unir
total_merges = 0
for fn in FILES:
    out_lines = []
    merges = 0
    for line in open(fn, encoding="utf-8"):
        nl = "\n" if line.endswith("\n") else ""
        raw = line[:-1] if nl else line
        if "=" in raw:
            out_lines.append(raw + nl)
            continue
        toks = raw.split(" ")
        parsed = [split_tok(t) for t in toks]
        result = []
        i = 0
        n = len(toks)
        while i < n:
            p = parsed[i]
            if not p or p[2] != "":   # token raro o con puntuacion final -> no es inicio de fragmento
                result.append(toks[i]); i += 1; continue
            pre, core, post = p
            j = i + 1
            merged_core = core
            consumed = i
            cur_post = post
            while j < n and parsed[j]:
                npre, ncore, npost = parsed[j]
                if npre != "" or not ncore[:1].islower():
                    break
                cand = merged_core + ncore
                a_ok, b_ok, cand_ok = is_valid(merged_core), is_valid(ncore), is_valid(cand)
                if cand_ok and not (a_ok and b_ok):
                    merged_core = cand
                    consumed = j
                    cur_post = npost
                    merges += 1
                    if npost != "":
                        break
                    j += 1
                else:
                    break
            if consumed > i:
                result.append(pre + merged_core + cur_post)
                i = consumed + 1
            else:
                result.append(toks[i]); i += 1
        out_lines.append(" ".join(result) + nl)
    # backup + escribir
    if not os.path.exists(fn + ".bak"):
        os.rename(fn, fn + ".bak")
    else:
        pass
    open(fn, "w", encoding="utf-8").write("".join(out_lines))
    total_merges += merges
    print(f"{os.path.basename(fn)}: {merges} uniones")
print(f"TOTAL: {total_merges} uniones")
