# -*- coding: utf-8 -*-
"""
Script: translate_templates.py
- Walks `templates/` and `your_app/templates/` and remplace des phrases communes en arabe
    par leurs équivalents français.
- Écrit un rapport `translation_report.txt` listant les fichiers contenant encore
    des caractères arabes pour relecture manuelle.

Usage:
    - Dry-run (par défaut) : ne modifie pas les fichiers, affiche un résumé.
    - Pour appliquer les modifications : passez `--apply`.
    - Choisir la langue des messages : `--lang fr|en` (par défaut `fr`).

Run from any path; the script détecte la racine `my_project` automatiquement.
"""
import os
import io
import re
import sys
import argparse

# Déterminer la racine du projet (le dossier qui contient ce script est `.../my_project/scripts`)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

ROOTS = [
        os.path.join(PROJECT_ROOT, 'templates'),
        os.path.join(PROJECT_ROOT, 'your_app', 'templates'),
]

MAPPING = {
    # Registration / auth
    'تسجيل الدخول': 'Connexion',
    'دخول': 'Se connecter',
    'تسجيل': "S'inscrire",
    'سجل': 'Enregistrer',

    # Patients
    'المرضى': 'Patients',
    'قائمة المرضى': 'Liste des patients',
    'تفاصيل المريض': 'Détails du patient',
    'حذف المريض': 'Supprimer le patient',
    'تعديل': 'Modifier',
    'حذف': 'Supprimer',
    'لا يوجد مرضى.': 'Aucun patient.',

    # Doctors
    'الأطباء': 'Médecins',
    'قائمة الأطباء': 'Liste des médecins',
    'لا يوجد أطباء.': 'Aucun médecin.',

    # Measurements / dashboard
    'القياسات': 'Activité des mesures',
    'Mesures السكر': 'Mesures',
    'سجل قراءات السكر وتابع تطورك': "Enregistrez vos lectures de glycémie et suivez vos progrès",
    'إضافة القياس': 'Ajouter une mesure',
    'إضافة': 'Ajouter',
    'رسم بياني للMesures': 'Graphique des mesures',
    'سجل Mesures': 'Historique des mesures',
    'لم يتم S\'inscrire أي Mesures بعد': "Aucune mesure enregistrée pour le moment",

    # Foodtips / nutrition
    'نصائح مفيدة': 'Conseils utiles',
    'مواد تعليمية': 'Matériel éducatif',
    'اسم الوجبة *': 'Nom du repas *',
    'الكربوهيدرات (جرام)': 'Glucides (g)',
    'السعرات الحرارية': 'Calories',
    'إضافة الوجبة': 'Ajouter le repas',
    'الوجبات المسجلة': 'Repas enregistrés',

    # Messages
    'ارسال رسالة': 'Envoyer un message',
    'ارسال': 'Envoyer',
    'ارسال رسالة جديدة': 'Nouveau message',

    # Buttons / generic
    'حفظ التغييرات': 'Enregistrer les modifications',
    'نعم': 'Oui',
    'لا': 'Non',
    'موافقة': 'Confirmer',

    # Misc
    'تفاصيل': 'Détails',
    'الموجود': 'Disponible',
}












# Sort keys by length desc to avoid partial replacements
# Build a single compiled regex that matches any mapping key (longest first)
sorted_keys = sorted(MAPPING.keys(), key=len, reverse=True)
pattern = re.compile('|'.join(re.escape(k) for k in sorted_keys), flags=re.UNICODE)
arabic_re = re.compile(r'[\u0600-\u06FF]')

from concurrent.futures import ThreadPoolExecutor, as_completed

def _replace_matches(content, mapping, pattern):
    # use a callback to replace matched tokens
    def repl(m):
        return mapping.get(m.group(0), m.group(0))
    return pattern.sub(repl, content)

def _process_file(path, mapping, pattern, apply=False):
    try:
        with io.open(path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception:
        with io.open(path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()

    original = content
    new_content = _replace_matches(content, mapping, pattern)

    # Final lightweight cleanup for mixed punctuation and small Arabic tokens
    # Replace Arabic question mark and comma with Western equivalents
    new_content = new_content.replace('\u061F', '?') if '\u061F' in new_content else new_content
    new_content = new_content.replace('\u060C', ',') if '\u060C' in new_content else new_content
    # Also handle the actual characters directly (safer across editors)
    new_content = new_content.replace('؟', '?')
    new_content = new_content.replace('،', ',')
    # Replace 'من ' before a template variable with 'De '
    new_content = re.sub(r"من\s+(?=\{\{)", 'De ', new_content)

    updated = False
    if new_content != original:
        updated = True
        if apply:
            try:
                bak = path + '.bak'
                with io.open(bak, 'w', encoding='utf-8') as bf:
                    bf.write(original)
                with io.open(path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
            except Exception:
                pass

    remaining_snippets = []
    if arabic_re.search(new_content):
        for i, line in enumerate(new_content.splitlines(), start=1):
            if arabic_re.search(line):
                remaining_snippets.append(f"{i}: {line.strip()}")

    return {'path': path, 'updated': updated, 'snippets': remaining_snippets}


def _gather_files(roots):
    files = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            for fn in filenames:
                if fn.lower().endswith(('.html', '.htm', '.txt')):
                    files.append(os.path.join(dirpath, fn))
    return files


def _print(msg, lang='fr'):
    """Helper to print messages in selected language (currently fr/en)."""
    print(msg)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Translate templates (Arabic -> French)')
    parser.add_argument('--apply', action='store_true', help='Apply changes to files instead of dry-run')
    parser.add_argument('--lang', choices=['fr', 'en'], default='fr', help='Language for messages')
    args = parser.parse_args(argv)

    # Re-run the translation logic with the same mappings
    # (mappings defined above in this file)
    # Prepare for faster replacements
    mapping_local = MAPPING.copy()
    pattern_local = re.compile('|'.join(re.escape(k) for k in sorted(mapping_local.keys(), key=len, reverse=True)), flags=re.UNICODE)

    files = _gather_files(ROOTS)

    report_local = []
    updated_files_local = []

    # Use threads for IO-bound work; choose worker count sensibly
    max_workers = min(8, (os.cpu_count() or 4) * 2)
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = {ex.submit(_process_file, p, mapping_local, pattern_local, args.apply): p for p in files}
        for fut in as_completed(futures):
            res = fut.result()
            if res['updated']:
                updated_files_local.append(res['path'])
            if res['snippets']:
                report_local.append({'file': res['path'], 'snippets': res['snippets']})

    out_report = os.path.join(PROJECT_ROOT, 'translation_report.txt')
    with io.open(out_report, 'w', encoding='utf-8') as rf:
        if args.lang == 'fr':
            rf.write('Rapport de traduction\n')
            rf.write('Fichiers modifiés:\n')
        else:
            rf.write('Translation run report\n')
            rf.write('Updated files:\n')
        for p in updated_files_local:
            rf.write(p + '\n')
        if args.lang == 'fr':
            rf.write('\nFichiers contenant encore des caractères arabes:\n')
        else:
            rf.write('\nFiles still containing Arabic characters:\n')
        for r in report_local:
            rf.write('\n' + r['file'] + '\n')
            for s in r['snippets'][:20]:
                rf.write('  ' + s + '\n')

    summary_local = {
        'updated_count': len(updated_files_local),
        'remaining_files_with_arabic': len(report_local),
        'report_path': out_report,
    }

    summary_path = os.path.join(PROJECT_ROOT, 'translation_summary.txt')
    with io.open(summary_path, 'w', encoding='utf-8') as sf:
        sf.write(str(summary_local) + '\n')

    if args.lang == 'fr':
        print('Passage de traduction terminé. Mis à jour %d fichiers; %d fichiers contiennent encore de l\'arabe. Rapport: %s' % (
            summary_local['updated_count'], summary_local['remaining_files_with_arabic'], summary_local['report_path']))
        if not args.apply:
            print('Mode dry-run — aucune écriture effectuée. Utilisez --apply pour appliquer les changements.')
    else:
        print('Translation pass complete. Updated %d files; %d files still contain Arabic. Report: %s' % (
            summary_local['updated_count'], summary_local['remaining_files_with_arabic'], summary_local['report_path']))
        if not args.apply:
            print('Dry-run mode — no files were written. Use --apply to apply changes.')


if __name__ == '__main__':
    main()
