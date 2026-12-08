#!/usr/bin/env python3
"""Сверка OCR-кандидатов с существующими вопросами и текстовыми источниками.

На выходе /tmp/opencode/merge_report.json:
  duplicate_of_existing — кандидаты-дубли уже имеющихся в тренажёре вопросов
  new_from_test         — новые вопросы, подтверждённые тестом (чистый текст оттуда)
  new_from_docx         — новые вопросы, подтверждённые DOCX-ключом
  unmatched_clusters    — кластеры без совпадений с источниками (нужна ручная проверка)
  conflicts             — противоречия (вопрос совпал, но правильный ответ — нет)
Отчёт только для анализа; ничего в src/ не записывает.
"""
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


LOOKALIKE = {'а': 'a', 'е': 'e', 'о': 'o', 'р': 'p', 'с': 'c', 'х': 'x', 'у': 'y',
             'в': 'b', 'н': 'h', 'к': 'k', 'м': 'm', 'т': 't', 'п': 'n'}


def normalize(s: str) -> str:
    s = s.lower().replace('ё', 'е')
    s = s.replace('¬', ' не ')
    s = re.sub(r'(?<![0-9a-zа-я])[-~]\s*(?=[a-zа-яa-z])', ' не ', s)
    s = re.sub(r'\b7\s*\(', 'не (', s)  # OCR: ¬( читается как 7(
    s = s.replace('$', 's')             # OCR: S-триггер читается как $-триггер
    s = re.sub(r'(?<![0-9a-zа-я])з(?=\s*[xх]\d)', '3', s)  # OCR: 3x8 читается как Зх8
    s = s.replace('⊕', ' xor ')
    s = re.sub(r'\b(хог|xog|хor|xor)\b', ' xor ', s)
    s = re.sub(r'(?<=\d)\s*[xх×*]\s*(?=\d)', 'x', s)
    s = s.replace('^', '')
    s = ''.join(LOOKALIKE.get(ch, ch) for ch in s)
    s = re.sub(r'[^\w\s]', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def key(s: str) -> str:
    return normalize(s).replace(' ', '')


def tokens(s: str):
    return [t for t in normalize(s).split() if len(t) > 1 or t.isdigit()]


def numbers(s: str):
    return re.findall(r'\d+', normalize(s))


def similarity(a: str, b: str) -> float:
    ka, kb = key(a), key(b)
    if not ka or not kb:
        return 0.0
    if ka == kb:
        return 1.0
    ratio = SequenceMatcher(None, ka, kb).ratio()
    ta, tb = set(tokens(a)), set(tokens(b))
    jac = len(ta & tb) / max(len(ta | tb), 1)
    return 0.7 * ratio + 0.3 * jac


def numbers_ok(a: str, b: str) -> bool:
    na, nb = numbers(a), numbers(b)
    if na == nb:
        return True
    if not na or not nb:
        return False
    return False


def best_match(text, pool, key_name='question', thr=0.88):
    """pool: список dict с полем key_name. Возвращает (score, item) лучшего совпадения."""
    best, best_item = 0.0, None
    for item in pool:
        cand = item[key_name]
        if not numbers_ok(text, cand):
            continue
        sc = similarity(text, cand)
        if sc > best:
            best, best_item = sc, item
    return (best, best_item) if best >= thr else (best, None)


def variant_match(cand_text, variants):
    """Индекс варианта источника, лучше всего совпадающего с cand_text.

    Ничья между вариантами (напр. «A+B» и «A·B» после нормализации) -> (None, best):
    такие короткие формулы разрешаются только ручной проверкой по скриншоту.
    """
    if not cand_text:
        return None, 0.0
    scores = [(similarity(cand_text, v), i) for i, v in enumerate(variants)]
    scores.sort(reverse=True)
    best_s, best_i = scores[0]
    if len(scores) > 1 and scores[1][0] >= best_s - 0.03:
        return None, best_s
    return best_i, best_s


def load_existing():
    ts = (ROOT / 'src/data/questions.ts').read_text()
    arr = ts[ts.index('export const questions'):]
    arr = arr[arr.index('= [') + 2:arr.rindex(']') + 1]
    return json.loads(arr)


def main():
    existing = load_existing()
    text = json.loads(Path('/tmp/text_questions.json').read_text())
    checked, test, docx = text['checked'], text['test'], text['docx']
    cands = json.loads(Path('/tmp/opencode/ocr_candidates.json').read_text())

    usable = [c for c in cands if c.get('question') and c.get('correct') is not None and len(c.get('variants', [])) >= 2]
    discarded = [c for c in cands if c not in usable]

    report = {
        'existing_in_trainer': len(existing),
        'candidates_total': len(cands),
        'candidates_usable': len(usable),
        'discarded_incomplete': len(discarded),
        'duplicate_of_existing': [],
        'new_from_test': [],
        'new_from_docx': [],
        'unmatched_clusters': [],
        'conflicts': [],
    }

    # лучший (чистый, не фото, без пропусков, уверенный OCR) кандидат — первым:
    # именно он станет представителем при дублях между скриншотами
    def cand_rank(c):
        photo = bool(c.get('size') and c['size'][0] > 1000 and c['size'][1] / max(c['size'][0], 1) >= 0.7)
        return (1 if photo else 0, 1 if c.get('missing_variant') else 0, -c.get('conf', 0))

    usable.sort(key=cand_rank)

    remaining = []
    for c in usable:
        # 1) дубль существующего?
        sc, ex = best_match(c['question'], existing, thr=0.88)
        if ex:
            report['duplicate_of_existing'].append({
                'image': c['image'], 'number': c.get('number'), 'score': round(sc, 3),
                'existing_id': ex['id'], 'existing_question': ex['question'],
                'ocr_question': c['question'], 'ocr_correct_text': c['variants'][c['correct']] if c['correct'] < len(c['variants']) else None,
                'existing_correct_text': ex['variants'][ex['correct']],
            })
            continue

        # 2) совпадение с тестом (чистые вопрос+варианты, правильный — по красной метке OCR)
        sc_t, t_item = best_match(c['question'], test, thr=0.85)
        handled = False
        if t_item:
            corr_text = c['variants'][c['correct']] if c['correct'] < len(c['variants']) else ''
            vi, vs = variant_match(corr_text, t_item['variants'])
            if not corr_text and len(c['variants']) == len(t_item['variants']):
                vi, vs = c['correct'], 1.0  # пустой слот выровнят по позиции
            if vi is not None and vs >= 0.6:
                # вариант из теста не должен совпадать с кандидатом, уже добавленным оттуда
                dup = any(similarity(t_item['question'], x['question']) >= 0.9 and numbers_ok(t_item['question'], x['question'])
                          for x in report['new_from_test'])
                if not dup:
                    report['new_from_test'].append({
                        'image': c['image'], 'number': c.get('number'), 'score': round(sc_t, 3),
                        'question': t_item['question'], 'variants': t_item['variants'], 'correct': vi,
                        'correct_text': t_item['variants'][vi], 'ocr_question': c['question'],
                        'ocr_correct_text': corr_text, 'source': f"Тест_Электроника.md №{t_item.get('number')}",
                        'missing_variant': c.get('missing_variant', False),
                    })
                handled = True
            else:
                report['conflicts'].append({
                    'image': c['image'], 'reason': 'вопрос совпал с тестом, но правильный вариант не нашёлся в вариантах теста',
                    'ocr_question': c['question'], 'test_question': t_item['question'],
                    'ocr_correct_text': corr_text, 'test_variants': t_item['variants'], 'variant_score': round(vs, 3),
                })
                handled = True
        if handled:
            continue

        # 3) совпадение с DOCX (чистый вопрос + сверка правильного ответа с ключом)
        sc_d, d_item = best_match(c['question'], docx, thr=0.85)
        if d_item and numbers_ok(c['question'], d_item['question']):
            corr_text = c['variants'][c['correct']] if c['correct'] < len(c['variants']) else ''
            vs = similarity(corr_text, d_item['answer']) if corr_text else 0.0
            if corr_text and vs >= 0.6:
                dup = any(similarity(d_item['question'], x['question']) >= 0.9 and numbers_ok(d_item['question'], x['question'])
                          for x in report['new_from_docx'])
                if not dup:
                    report['new_from_docx'].append({
                        'image': c['image'], 'number': c.get('number'), 'score': round(sc_d, 3),
                        'question': d_item['question'], 'variants': c['variants'], 'correct': c['correct'],
                        'correct_text': corr_text, 'docx_answer': d_item['answer'],
                        'agreement': round(vs, 3),
                        'source': f"DOCX №{d_item.get('number')} + скриншот {c['image']}",
                        'missing_variant': c.get('missing_variant', False),
                        'ocr_question': c['question'],
                    })
                continue
            else:
                report['conflicts'].append({
                    'image': c['image'], 'reason': 'вопрос совпал с DOCX, но правильный вариант OCR не совпал с ключом DOCX',
                    'ocr_question': c['question'], 'docx_question': d_item['question'],
                    'docx_answer': d_item['answer'], 'ocr_correct_text': corr_text, 'agreement': round(vs, 3),
                    'ocr_variants': c['variants'], 'ocr_correct': c['correct'],
                })
                continue

        remaining.append(c)

    # 4) кластеризация оставшихся между собой
    clusters = []
    for c in remaining:
        placed = False
        for cl in clusters:
            rep = cl[0]
            if numbers_ok(c['question'], rep['question']) and similarity(c['question'], rep['question']) >= 0.90:
                cl.append(c)
                placed = True
                break
        if not placed:
            clusters.append([c])

    def rep_rank(c):
        photo = bool(c.get('size') and c['size'][1] / max(c['size'][0], 1) >= 0.7 and c['size'][0] > 1000)
        return (0 if not photo else 1, 1 if c.get('missing_variant') else 0, -c.get('conf', 0))

    for cl in clusters:
        cl_sorted = sorted(cl, key=rep_rank)
        rep = cl_sorted[0]
        report['unmatched_clusters'].append({
            'representative': {k: rep.get(k) for k in ('image', 'number', 'question', 'variants', 'correct', 'conf', 'missing_variant')},
            'images': [{'image': x['image'], 'number': x.get('number'),
                        'correct_text': x['variants'][x['correct']] if x.get('correct') is not None and x['correct'] < len(x.get('variants', [])) else None}
                       for x in cl],
            'count': len(cl),
        })

    Path('/tmp/opencode/merge_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"existing={report['existing_in_trainer']} candidates={report['candidates_total']} usable={report['candidates_usable']} discarded={report['discarded_incomplete']}")
    print(f"duplicates_of_existing={len(report['duplicate_of_existing'])}")
    print(f"new_from_test={len(report['new_from_test'])} new_from_docx={len(report['new_from_docx'])}")
    print(f"unmatched_clusters={len(report['unmatched_clusters'])} conflicts={len(report['conflicts'])}")
    for sep in ('new_from_test', 'new_from_docx'):
        print(f'\n--- {sep} ---')
        for x in report[sep]:
            print(f"- [{x['image'][:8]} №{x.get('number')}] {x['question']}  => {x['correct_text']!r} (score {x['score']})")
    print('\n--- conflicts ---')
    for x in report['conflicts']:
        print(f"- [{x['image'][:8]}] {x.get('ocr_question')} | {x['reason']}")
    print('\n--- unmatched clusters ---')
    for x in report['unmatched_clusters']:
        r = x['representative']
        print(f"- [{r['image'][:8]} №{r.get('number')}] x{x['count']} {r['question']} => {(r['variants'][r['correct']] if r.get('correct') is not None and r['correct'] < len(r.get('variants', [])) else None)!r} missing={r.get('missing_variant')}")


if __name__ == '__main__':
    main()
