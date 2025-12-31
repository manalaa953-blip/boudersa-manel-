# -*- coding: utf-8 -*-
"""
Dry-run for translate_templates.py
- Loads `scripts/translate_templates.py` mappings and reports unified diffs
  for any `.html`, `.htm`, or `.txt` files under the same roots, without
  writing changes.

Run from project root with the project's Python.
"""
import os
import io
import re
import sys
import difflib

# Try a couple of likely locations (project root and `my_project` subfolder)
possible = [
    os.path.join(os.getcwd(), 'scripts', 'translate_templates.py'),
    os.path.join(os.getcwd(), 'my_project', 'scripts', 'translate_templates.py'),
]
SCRIPT_PATH = None
for p in possible:
    if os.path.exists(p):
        SCRIPT_PATH = p
        break

if not SCRIPT_PATH:
    print('Could not find translate_templates.py in expected locations:')
    for p in possible:
        print('  ', p)
    sys.exit(1)

# Execute the original script in an isolated namespace to obtain MAPPING and ROOTS
ns = {}
with io.open(SCRIPT_PATH, 'r', encoding='utf-8') as f:
    code = f.read()
exec(compile(code, SCRIPT_PATH, 'exec'), ns)

MAPPING = ns.get('MAPPING')
ROOTS = ns.get('ROOTS')

if not MAPPING or not ROOTS:
    print('Mapping or roots not found in', SCRIPT_PATH)
    sys.exit(1)

sorted_keys = sorted(MAPPING.keys(), key=len, reverse=True)
arabic_re = re.compile(r'[\u0600-\u06FF]')

changed_files = []

for root in ROOTS:
    if not os.path.isdir(root):
        continue
    for dirpath, dirnames, filenames in os.walk(root):
        for fn in filenames:
            if not fn.lower().endswith(('.html', '.htm', '.txt')):
                continue
            path = os.path.join(dirpath, fn)
            try:
                with io.open(path, 'r', encoding='utf-8') as f:
                    original = f.read()
            except Exception:
                with io.open(path, 'r', encoding='utf-8', errors='replace') as f:
                    original = f.read()

            content = original
            for k in sorted_keys:
                if k in content:
                    content = content.replace(k, MAPPING[k])

            if content != original:
                changed_files.append(path)
                # produce a unified diff
                orig_lines = original.splitlines(keepends=True)
                new_lines = content.splitlines(keepends=True)
                diff = difflib.unified_diff(orig_lines, new_lines,
                                            fromfile=path, tofile=path + ' (dry-run)', lineterm='')
                print('--- Diff for', path)
                for line in diff:
                    print(line)
                print('\n')

if not changed_files:
    print('Dry-run complete. No files would be changed.')
else:
    print('Dry-run complete. %d files would be changed.' % len(changed_files))
