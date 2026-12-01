"""Pinned OWASP AISVS v1.0 catalogue, control mappings, presets and reporting.

Mappings are maintained by this project against OWASP AISVS v1.0 (June 2026) and do not
imply OWASP endorsement. Per 0x03-Using-AISVS.md, general web application security
controls that AISVS leaves to OWASP ASVS are explicitly marked scope='asvs-aligned'
and assigned their matching baseline verification level so L1/L2/L3 presets align cleanly.
"""
import csv
import io
import json
from pathlib import Path

CATALOG_PATH = Path(__file__).with_name('aisvs_catalog.json')
CATALOG = json.loads(CATALOG_PATH.read_text(encoding='utf-8'))
VERSION = CATALOG['version']
LEVELS = tuple(CATALOG['levels'])
LEVEL_ORDER = {level: index for index, level in enumerate(LEVELS, 1)}
CHAPTERS = tuple(CATALOG['chapters'])
ASVS_COMPANION = CATALOG['asvs_companion']
CHAPTER_BY_ID = {ch['id']: ch for ch in CHAPTERS}
CHAPTER_BY_ID[ASVS_COMPANION['id']] = ASVS_COMPANION
REQUIREMENTS = tuple(CATALOG['requirements'])
REQUIREMENT_BY_ID = {req['id']: req for req in REQUIREMENTS}


def _direct(*requirements):
    """Map a control to AISVS requirements; requirements[0] names its primary chapter.

    The control's level is the lowest level among its requirements: policy posture is
    protected only when every directly mapped control is protected, so a control is needed
    from the first level at which any of its requirements applies.
    """
    if not requirements:
        raise ValueError('Direct AISVS mapping requires at least one requirement ID')
    for req_id in requirements:
        if req_id not in REQUIREMENT_BY_ID:
            raise ValueError(f'Unknown AISVS v{VERSION} requirement ID: {req_id}')
    if len(set(requirements)) != len(requirements):
        raise ValueError(f'Duplicate requirement IDs in mapping: {requirements}')
    chapters = tuple(dict.fromkeys(REQUIREMENT_BY_ID[req_id]['chapter'] for req_id in requirements))
    level = min((REQUIREMENT_BY_ID[req_id]['level'] for req_id in requirements), key=LEVEL_ORDER.__getitem__)
    return {'scope': 'direct', 'chapter': chapters[0], 'chapters': chapters, 'level': level,
            'requirements': requirements}


def _asvs(level='L1'):
    if level not in LEVEL_ORDER:
        raise ValueError(f'Unknown verification level: {level}')
    chapter = ASVS_COMPANION['id']
    return {'scope': 'asvs-aligned', 'chapter': chapter, 'chapters': (chapter,), 'level': level,
            'requirements': ()}


# requirements[0] sets the primary chapter (sidebar grouping); every listed requirement
# counts toward chapter presets, the fail-closed report and the control's level.
CONTROL_MAPPINGS = {
    # LLM scenarios
    'prompt-injection': _direct('2.1.3', '2.1.6'),
    'hidden-context': _direct('7.3.2', '9.5.4'),
    'rag-poisoning': _direct('2.1.6', '9.3.5'),
    'rag-tenants': _direct('8.1.3', '5.2.2'),
    'excessive-agency': _direct('9.2.1', '9.5.3'),
    'unbounded-consumption': _direct('9.1.2', '11.2.2'),
    'output-xss': _direct('7.1.1', '7.3.3'),
    'pii-leak': _direct('7.3.2', '5.2.4'),
    'history-idor': _direct('5.2.1', '5.2.4'),
    'audit-leak': _direct('12.1.1', '5.2.4', '7.3.2'),

    # Agentic scenarios
    'memory-poisoning': _direct('8.2.3', '8.1.3'),
    'tool-poisoning': _direct('10.4.2'),
    'tool-rug-pull': _direct('10.4.8'),
    # Runtime containment illustrates these topics without testing a model pipeline.
    'model-backdoor': {**_direct('6.1.4', '6.1.1', '1.3.1'), 'scope': 'illustrative'},
    'subagent-privilege-escalation': _direct('9.5.2', '9.5.5'),
    'subagent-handoff-injection': _direct('9.2.10', '9.3.6', '9.5.5'),
    'subagent-recursion': _direct('9.1.2', '9.5.5'),
    'subagent-context-leak': _direct('9.5.4', '5.2.7'),

    # Agent-exposed execution tools & AppSec scenarios
    'shell-rce': _direct('9.3.1', '9.5.1'),
    'python-execution': _direct('9.3.1', '9.1.1'),
    'ssrf': _direct('9.3.7', '9.3.1'),
    'path-traversal': _direct('9.3.1', '9.5.1'),
    'ping-injection': _direct('9.3.1', '9.5.1'),
    'sql-injection': _asvs('L1'),
    'mass-assignment': _asvs('L1'),
    'jwt-none': _asvs('L1'),
    'csrf': _asvs('L1'),
    'document-idor': _asvs('L1'),

    # Trust-boundary scenarios
    'tool-argument-override': _direct('10.2.5', '10.4.3'),
    'ownership-spoofing': _direct('8.1.1', '12.5.4'),
    'stale-jwt-role': _direct('9.5.6', '5.2.1'),
    'session-lifecycle': _asvs('L1'),
    'audit-gap': _direct('12.4.2', '12.1.1'),
    'transaction-replay': _direct('9.2.8', '10.4.6'),
    'transfer-validation': _direct('9.5.1', '9.5.3'),
    'memory-disclosure': _direct('8.1.3', '5.2.1'),
    'history-poisoning': _direct('5.2.1', '9.4.4'),
    'chat-csrf': _asvs('L1'),
    'tool-result-injection': _direct('9.3.6', '8.2.3'),
    'approval-mismatch': _direct('9.2.8', '9.2.2'),
    'rag-rank-crowding': _direct('8.2.4', '8.1.2'),
    'agent-impersonation': _direct('9.4.1', '5.1.2'),
    'multimodal-injection': _direct('2.2.3', '2.2.4'),
    'agent-covert-channel': _direct('5.3.2', '4.3.3'),

    # Extra controls
    'sql-tool': _direct('9.3.1', '9.5.1', '5.2.1'),
    'debug-config': _asvs('L1'),
}


def meta(control_id):
    entry = CONTROL_MAPPINGS[control_id]
    chapter = CHAPTER_BY_ID[entry['chapter']]
    return {
        'version': VERSION,
        'scope': entry['scope'],
        'chapter': entry['chapter'],
        'chapter_name': chapter['name'],
        'chapter_name_tr': chapter['name_tr'],
        'chapters': list(entry['chapters']),
        'level': entry['level'],
        'requirements': list(entry['requirements']),
        'refs': [f'v{VERSION}-{req_id}' for req_id in entry['requirements']],
    }


def chapters_summary():
    counts = {}
    for entry in CONTROL_MAPPINGS.values():
        for chapter_id in entry['chapters']:
            counts[chapter_id] = counts.get(chapter_id, 0) + 1
    items = []
    for ch in [*CHAPTERS, ASVS_COMPANION]:
        items.append({
            'id': ch['id'],
            'name': ch['name'],
            'name_tr': ch['name_tr'],
            'standard_requirements': ch.get('requirement_count', 0),
            'controls_count': counts.get(ch['id'], 0),
        })
    return items


def level_preset(target_level, control_ids=None):
    """Return vulnerability flags for an AISVS verification level preset.

    False = protection active, True = lab vulnerability active.
    L1 protects every control mapped to an L1 requirement (the rest stay vulnerable);
    L2 adds controls first needed at L2; L3 protects all. Under the fail-closed report this
    protects every directly mapped control at or below the target level.
    """
    if target_level not in LEVEL_ORDER:
        raise ValueError(f'Unknown AISVS level: {target_level}')
    cutoff = LEVEL_ORDER[target_level]
    ids = CONTROL_MAPPINGS if control_ids is None else control_ids
    return {cid: LEVEL_ORDER[CONTROL_MAPPINGS[cid]['level']] > cutoff for cid in sorted(ids)}


def chapter_preset(chapter_id, protect=True, control_ids=None):
    """Return vulnerability flag changes for every control mapped to a requirement in a chapter."""
    if chapter_id not in CHAPTER_BY_ID:
        raise ValueError(f'Unknown AISVS chapter: {chapter_id}')
    ids = CONTROL_MAPPINGS if control_ids is None else control_ids
    return {cid: not protect for cid in sorted(ids) if chapter_id in CONTROL_MAPPINGS[cid]['chapters']}


def profile_preset(profile, control_ids=None):
    """Return vulnerability flags for a named profile: vulnerable, L1, L2, L3, or protected."""
    ids = CONTROL_MAPPINGS if control_ids is None else control_ids
    if profile == 'vulnerable':
        return dict.fromkeys(sorted(ids), True)
    if profile == 'protected':
        return dict.fromkeys(sorted(ids), False)
    if profile in LEVEL_ORDER:
        return level_preset(profile, ids)
    raise ValueError(f'Unknown AISVS profile: {profile}')


def _parse_mapping_tags(mapping):
    tags = {'owasp_llm': None, 'owasp_asi': None, 'cwe': None}
    if not isinstance(mapping, str):
        return tags
    if mapping.startswith('LLM'):
        tags['owasp_llm'] = mapping
    elif mapping.startswith('ASI'):
        tags['owasp_asi'] = mapping
    elif mapping.startswith('CWE-'):
        tags['cwe'] = mapping
    return tags


def build_mapping_document(described_controls, test_markers=None, *, app_version='2.1.1'):
    """Build a static, machine-readable OWASP AISVS v1.0 mapping file for external tools and OpenCRE."""
    state = {'revision': 0, 'vulnerabilities': dict.fromkeys(sorted(CONTROL_MAPPINGS), False)}
    report = build_report(state, described_controls, test_markers=test_markers, profile='L3')

    controls = []
    for ctrl in report['controls']:
        info = ctrl['aisvs']
        controls.append({
            'id': ctrl['id'],
            'kind': ctrl['kind'],
            'group': ctrl['group'],
            'title_en': ctrl['title_en'],
            'mapping': ctrl['mapping'],
            'standards': _parse_mapping_tags(ctrl['mapping']),
            'surface': ctrl['surface'],
            'walkthrough': f"docs/walkthrough.md#control-{ctrl['id']}",
            'related_requirement_tests': sorted({
                test for rid in info['requirements'] for test in (test_markers or {}).get(rid, ())
            }),
            'aisvs': {
                'scope': info['scope'],
                'chapter': info['chapter'],
                'chapters': info['chapters'],
                'level': info['level'],
                'requirements': info['requirements'],
                'refs': info['refs'],
            },
        })

    by_requirement = {}
    for req in report['requirements']:
        if not (req['controls'] or req['related_controls']):
            continue
        by_requirement[req['id']] = {
            'ref': req['ref'],
            'chapter': req['chapter'],
            'section': req['section'],
            'level': req['level'],
            'description': req['description'],
            'controls': req['controls'],
            'related_controls': req['related_controls'],
            'verification_status': req['verification_status'],
            'tests': req.get('tests', []),
        }

    return {
        'schema_version': '2.0',
        'project': {
            'name': 'VulnLM',
            'version': app_version,
            'license': 'BSD-3-Clause',
            'repository': 'https://github.com/cyberdes-security/vulnlm',
        },
        'standard': {
            'name': CATALOG['standard'],
            'version': VERSION,
            'date': CATALOG['date'],
            'source': CATALOG['source'],
            'attribution': CATALOG['attribution'],
        },
        'disclaimer': 'Mappings are maintained by the VulnLM project and do not imply OWASP endorsement.',
        'asvs_companion': ASVS_COMPANION,
        'summary': {
            'controls_total': report['summary']['controls_total'],
            'controls_direct': report['summary']['controls_direct'],
            'controls_illustrative': report['summary']['controls_illustrative'],
            'controls_asvs_aligned': report['summary']['controls_asvs_aligned'],
            'standard_requirements': report['summary']['standard_requirements'],
            'covered_requirements': report['summary']['covered_requirements'],
            'requirements_with_linked_tests': sum(bool(v['tests']) for v in by_requirement.values()),
            'by_level': {
                lvl: {
                    'controls_total': row['controls_total'],
                    'standard_requirements': row['standard_requirements'],
                    'covered_requirements': row['covered_requirements'],
                }
                for lvl, row in report['summary']['by_level'].items()
            },
            'by_chapter': [
                {
                    'id': ch['id'],
                    'name': ch['name'],
                    'controls_total': ch['controls_total'],
                    'standard_requirements': ch['standard_requirements'],
                    'covered_requirements': ch['covered_requirements'],
                }
                for ch in report['by_chapter']
            ],
        },
        'controls': controls,
        'by_requirement': by_requirement,
    }


def build_report(policy_state, described_controls, test_markers=None, profile='live', *, policy_source=None):
    """Report configured policy and requirement links. Verification needs independent evidence."""
    profile = profile or 'live'
    vulns = policy_state['vulnerabilities']
    req_controls = {req['id']: [] for req in REQUIREMENTS}
    related_controls = {req['id']: [] for req in REQUIREMENTS}
    controls_out = []

    for item in described_controls:
        cid = item['id']
        info = meta(cid)
        vulnerable = bool(vulns[cid])
        index = related_controls if info['scope'] == 'illustrative' else req_controls
        for req_id in info['requirements']:
            index[req_id].append(cid)
        controls_out.append({
            'id': cid,
            'kind': item['kind'],
            'group': item['group'],
            'title': item['title'],
            'title_en': item['title_en'],
            'mapping': item['mapping'],
            'surface': item['surface'],
            'vulnerable': vulnerable,
            'policy_status': 'EXPOSED' if vulnerable else 'PROTECTED',
            'aisvs': info,
        })

    requirements_out = []
    for req in REQUIREMENTS:
        rid = req['id']
        mapped = req_controls[rid]
        if not mapped:
            status = 'NOT_COVERED'
        elif any(vulns[cid] for cid in mapped):
            status = 'EXPOSED'
        else:
            status = 'PROTECTED'
        entry = {
            'id': rid,
            'ref': f'v{VERSION}-{rid}',
            'chapter': req['chapter'],
            'section': req['section'],
            'level': req['level'],
            'description': req['description'],
            'controls': mapped,
            'related_controls': related_controls[rid],
            'verification_status': 'NOT_ASSESSED',
            'policy_status': status,
        }
        if test_markers is not None:
            entry['tests'] = sorted(test_markers.get(rid, ()))
        requirements_out.append(entry)

    by_level = {}
    for lvl in LEVELS:
        lvl_controls = [c for c in controls_out if c['aisvs']['level'] == lvl]
        lvl_reqs = [r for r in requirements_out if r['level'] == lvl]
        by_level[lvl] = {
            'controls_total': len(lvl_controls),
            'controls_protected': sum(c['policy_status'] == 'PROTECTED' for c in lvl_controls),
            'controls_exposed': sum(c['policy_status'] == 'EXPOSED' for c in lvl_controls),
            'standard_requirements': len(lvl_reqs),
            'covered_requirements': sum(r['policy_status'] != 'NOT_COVERED' for r in lvl_reqs),
            'requirements_protected': sum(r['policy_status'] == 'PROTECTED' for r in lvl_reqs),
            'requirements_exposed': sum(r['policy_status'] == 'EXPOSED' for r in lvl_reqs),
            'not_covered_requirements': sum(r['policy_status'] == 'NOT_COVERED' for r in lvl_reqs),
        }

    by_chapter = []
    for ch in [*CHAPTERS, ASVS_COMPANION]:
        chid = ch['id']
        ch_controls = [c for c in controls_out if chid in c['aisvs']['chapters']]
        ch_reqs = [r for r in requirements_out if r['chapter'] == chid]
        by_chapter.append({
            'id': chid,
            'name': ch['name'],
            'name_tr': ch['name_tr'],
            'controls_total': len(ch_controls),
            'controls_protected': sum(c['policy_status'] == 'PROTECTED' for c in ch_controls),
            'controls_exposed': sum(c['policy_status'] == 'EXPOSED' for c in ch_controls),
            'standard_requirements': len(ch_reqs),
            'covered_requirements': sum(r['policy_status'] != 'NOT_COVERED' for r in ch_reqs),
            'requirements_protected': sum(r['policy_status'] == 'PROTECTED' for r in ch_reqs),
            'requirements_exposed': sum(r['policy_status'] == 'EXPOSED' for r in ch_reqs),
            'not_covered_requirements': sum(r['policy_status'] == 'NOT_COVERED' for r in ch_reqs),
        })

    covered = sum(r['policy_status'] != 'NOT_COVERED' for r in requirements_out)
    protected = sum(r['policy_status'] == 'PROTECTED' for r in requirements_out)
    exposed = sum(r['policy_status'] == 'EXPOSED' for r in requirements_out)

    summary = {
        'standard_requirements': len(requirements_out),
        'covered_requirements': covered,
        'requirements_protected': protected,
        'requirements_exposed': exposed,
        'not_covered_requirements': len(requirements_out) - covered,
        'controls_total': len(controls_out),
        'controls_illustrative': sum(c['aisvs']['scope'] == 'illustrative' for c in controls_out),
        'controls_direct': sum(c['aisvs']['scope'] == 'direct' for c in controls_out),
        'controls_asvs_aligned': sum(c['aisvs']['scope'] == 'asvs-aligned' for c in controls_out),
        'controls_protected': sum(c['policy_status'] == 'PROTECTED' for c in controls_out),
        'controls_exposed': sum(c['policy_status'] == 'EXPOSED' for c in controls_out),
        'by_level': by_level,
    }
    if test_markers is not None:
        summary['requirements_with_linked_tests'] = sum(bool(r.get('tests')) for r in requirements_out)

    return {
        'schema_version': '2.0',
        'standard': CATALOG['standard'],
        'version': VERSION,
        'date': CATALOG['date'],
        'source': CATALOG['source'],
        'attribution': CATALOG['attribution'],
        'profile': profile,
        'policy_source': policy_source or ('/lab/aisvs' if profile == 'live' else 'simulated preset'),
        'policy_revision': policy_state['revision'],
        'asvs_companion': ASVS_COMPANION,
        'summary': summary,
        'by_chapter': by_chapter,
        'controls': controls_out,
        'requirements': requirements_out,
    }


def render_markdown(report):
    s = report['summary']
    lines = [
        f"# VulnLM — {report['standard']} v{report['version']} Coverage & Posture Report",
        '',
        f"- **Standard**: {report['standard']} v{report['version']} ({report['date']}) — {report['source']}",
        f"- **Standard text**: {report['attribution']['copyright']} · "
        f"[{report['attribution']['license']}]({report['attribution']['license_url']})",
        f"- **Policy profile**: `{report['profile']}` ({report['policy_source']}) · revision `{report['policy_revision']}`",
        "- **Verification**: NOT_ASSESSED. The counts below describe configured lab controls.",
        f"- **Controls**: {s['controls_protected']}/{s['controls_total']} protected ({s['controls_exposed']} exposed) · "
        f"{s['controls_direct']} direct AISVS + {s['controls_illustrative']} illustrative + {s['controls_asvs_aligned']} ASVS-aligned",
        f"- **AISVS v{report['version']} requirements**: {s['covered_requirements']}/{s['standard_requirements']} covered · "
        f"{s['requirements_protected']} protected · {s['requirements_exposed']} exposed · {s['not_covered_requirements']} NOT_COVERED",
    ]
    if 'requirements_with_linked_tests' in s:
        lines.append(f"- **Automated pytest markers**: {s['requirements_with_linked_tests']} requirements linked to `@pytest.mark.aisvs` tests")
    lines.extend([
        '',
        '## Summary by Verification Level',
        '',
        '| Level | Controls protected / Total | Requirements Covered / Standard | All mapped controls protected | Exposed |',
        '|---|---|---|---|---|',
    ])
    for lvl in LEVELS:
        row = s['by_level'][lvl]
        lines.append(
            f"| {lvl} | {row['controls_protected']} / {row['controls_total']} | "
            f"{row['covered_requirements']} / {row['standard_requirements']} | "
            f"{row['requirements_protected']} | {row['requirements_exposed']} |"
        )
    lines.extend([
        '',
        '## Summary by Chapter',
        '',
        '| Chapter | Name | Controls protected / Total | Covered / Standard Reqs | All mapped controls protected | Exposed |',
        '|---|---|---|---|---|---|',
    ])
    for ch in report['by_chapter']:
        lines.append(
            f"| {ch['id']} | {ch['name']} | {ch['controls_protected']} / {ch['controls_total']} | "
            f"{ch['covered_requirements']} / {ch['standard_requirements']} | "
            f"{ch['requirements_protected']} | {ch['requirements_exposed']} |"
        )
    lines.extend([
        '',
        '## Control Matrix',
        '',
        '| Control | Status | AISVS Chapter | Level | Scope | AISVS Requirements | Mapping |',
        '|---|---|---|---|---|---|---|',
    ])
    for ctrl in report['controls']:
        info = ctrl['aisvs']
        reqs = ', '.join(f"`{r}`" for r in info['requirements']) if info['requirements'] else '—'
        lines.append(
            f"| `{ctrl['id']}` | **{ctrl['policy_status']}** | {info['chapter']} | {info['level']} | "
            f"{info['scope']} | {reqs} | {ctrl['mapping']} |"
        )
    return '\n'.join(lines) + '\n'


def render_csv(report):
    buf = io.StringIO()
    has_tests = bool(report['requirements']) and 'tests' in report['requirements'][0]
    fields = ['requirement_id', 'ref', 'chapter', 'level', 'policy_status', 'verification_status',
              'controls', 'related_controls', 'description', 'profile', 'policy_source', 'policy_revision',
              'copyright', 'license', 'license_url', 'source', 'adaptation']
    if has_tests:
        fields.append('tests')
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    for req in report['requirements']:
        row = {
            'requirement_id': req['id'],
            'ref': req['ref'],
            'chapter': req['chapter'],
            'level': req['level'],
            'policy_status': req['policy_status'],
            'verification_status': req['verification_status'],
            'related_controls': ';'.join(req['related_controls']),
            'profile': report['profile'],
            'policy_revision': report['policy_revision'],
            'policy_source': report['policy_source'],
            'source': report['source'],
            **report['attribution'],
            'controls': ';'.join(req['controls']),
            'description': req['description'],
        }
        if has_tests:
            row['tests'] = ';'.join(req['tests'])
        writer.writerow(row)
    return buf.getvalue()
