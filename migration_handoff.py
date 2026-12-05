#!/usr/bin/env python3
"""Offline, evidence-reference handoff checklist; does not inspect websites."""
import json
import sys

CHECKS = ('inventory', 'internal_links', 'destination_staging', 'old_url_staging', 'destination_live', 'old_url_live')
STATUSES = ('pass', 'fail', 'not_checked', 'excluded')

def filled(value):
    return isinstance(value, str) and bool(value.strip())

def evaluate(data):
    errors, blockers = [], []
    if not isinstance(data, dict):
        return {'valid': False, 'ready_for_review': False, 'errors': ['root must be an object'], 'blockers': []}
    if not filled(data.get('snapshot_ref')):
        errors.append('snapshot_ref is required')
    sources = data.get('sources')
    if not isinstance(sources, list) or not sources:
        errors.append('sources must be a nonempty list')
        sources = []
    ids, urls = set(), set()
    for i, item in enumerate(sources, 1):
        label = f'source[{i}]'
        if not isinstance(item, dict):
            errors.append(label + ' must be an object')
            continue
        for field, seen in (('id', ids), ('source_url', urls)):
            value = item.get(field)
            if not filled(value):
                errors.append(f'{label}.{field} is required')
            elif value.strip() in seen:
                errors.append(f'{label}.{field} duplicates an earlier source')
            else:
                seen.add(value.strip())
        decision = item.get('decision')
        if decision not in ('combine', 'keep', 'retire', 'pending'):
            errors.append(label + '.decision is invalid')
        elif decision == 'pending':
            blockers.append(label + ': disposition pending')
        elif not filled(item.get('decision_approval_ref')):
            blockers.append(label + ': disposition approval reference missing')
        if decision in ('combine', 'keep') and not filled(item.get('destination')):
            blockers.append(label + ': destination missing')
        action = item.get('old_url_action')
        if action not in ('redirect', 'gone', 'retain', 'pending'):
            errors.append(label + '.old_url_action is invalid')
        elif action == 'pending':
            blockers.append(label + ': old URL handling pending')
        else:
            if not filled(item.get('old_url_approval_ref')):
                blockers.append(label + ': old URL handling approval reference missing')
            if action == 'redirect':
                target = item.get('old_url_target')
                source = item.get('source_url')
                if not filled(target):
                    blockers.append(label + ': redirect target missing')
                elif filled(source) and source.strip() == target.strip():
                    blockers.append(label + ': redirect target matches source URL')
    checks = data.get('checks')
    if not isinstance(checks, dict):
        errors.append('checks must be an object')
        checks = {}
    for name in CHECKS:
        check = checks.get(name)
        if not isinstance(check, dict):
            errors.append(f'checks.{name} must be an object')
            continue
        status = check.get('status')
        if status not in STATUSES:
            errors.append(f'checks.{name}.status is invalid')
        elif status == 'pass':
            if not filled(check.get('evidence_ref')):
                blockers.append(f'{name}: pass requires evidence reference')
        elif status == 'excluded':
            if not filled(check.get('reason')) or not filled(check.get('approval_ref')):
                blockers.append(f'{name}: exclusion requires reason and approval reference')
        else:
            blockers.append(f'{name}: {status}')
    return {'valid': not errors, 'ready_for_review': not errors and not blockers, 'source_count': len(sources), 'errors': errors, 'blockers': blockers, 'scope_note': 'References and declarations are not independently verified; no website is accessed. Ready means ready for human review, not completed, accepted, or certified.'}

def reject_json_constant(token):
    raise ValueError(f'non-standard JSON constant: {token}')

def main():
    if len(sys.argv) != 2:
        print('Usage: python migration_handoff.py INPUT.json', file=sys.stderr)
        return 2
    try:
        with open(sys.argv[1], encoding='utf-8') as file:
            data = json.load(file, parse_constant=reject_json_constant)
        result = evaluate(data)
    except (OSError, ValueError) as exc:
        print(f'Input error: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result['ready_for_review'] else 1

if __name__ == '__main__':
    sys.exit(main())
