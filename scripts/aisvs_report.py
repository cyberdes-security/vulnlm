#!/usr/bin/env python3
"""Generate OWASP AISVS v1.0 coverage and posture reports for VulnLM.

Examples:
    python scripts/aisvs_report.py --url http://127.0.0.1:8000 --format markdown
    python scripts/aisvs_report.py --profile L2 --format json --include-tests
    python scripts/aisvs_report.py --url http://127.0.0.1:8000 --format csv -o aisvs.csv
"""
import argparse
import ast
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import aisvs


def _normalize_req_id(raw):
    value = str(raw).strip()
    if value.startswith('v') and '-' in value:
        _, _, value = value.partition('-')
    if value.upper().startswith('C') and '.' in value:
        head, rest = value[1:].split('.', 1)
        if head.isdigit():
            value = f'{int(head)}.{rest}'
    return value


def collect_test_markers(tests_dir=None):
    """Scan tests/*.py AST for @pytest.mark.aisvs(...) annotations without running tests."""
    directory = Path(tests_dir or (ROOT / 'tests'))
    mapping = {}
    for path in sorted(directory.glob('test_*.py')):
        tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for dec in node.decorator_list:
                if not isinstance(dec, ast.Call):
                    continue
                func = dec.func
                if not (isinstance(func, ast.Attribute) and func.attr == 'aisvs'):
                    continue
                for arg in dec.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        req_id = _normalize_req_id(arg.value)
                        mapping.setdefault(req_id, set()).add(f'{path.name}::{node.name}')
    return {key: sorted(values) for key, values in mapping.items()}


def fetch_remote(base_url, fmt):
    url = f"{base_url.rstrip('/')}/lab/aisvs?{urllib.parse.urlencode({'format': fmt})}"
    with urllib.request.urlopen(url, timeout=15) as response:
        return response.read().decode('utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Export VulnLM OWASP AISVS v1.0 coverage and posture report.')
    parser.add_argument('--format', choices=('json', 'markdown', 'csv'), default='markdown',
                        help='Output format (default: markdown).')
    parser.add_argument('--profile', choices=('current', 'vulnerable', 'L1', 'L2', 'L3', 'protected'),
                        default='current',
                        help='Policy profile to evaluate locally (ignored when --url is set).')
    parser.add_argument('--url', default='', help='Fetch live report from a running VulnLM base URL.')
    parser.add_argument('--include-tests', action='store_true',
                        help='Include @pytest.mark.aisvs test references from tests/.')
    parser.add_argument('--write-mapping', nargs='?', const=str(ROOT / 'aisvs-mapping.json'), default='',
                        help='Write the static machine-readable aisvs-mapping.json (default: repo root).')
    parser.add_argument('-o', '--output', default='', help='Write report to file instead of stdout.')
    args = parser.parse_args(argv)

    if args.write_mapping:
        from scenario_controls import IDS, describe_policy
        state = {'revision': 0, 'vulnerabilities': dict.fromkeys(sorted(IDS), False)}
        doc = aisvs.build_mapping_document(describe_policy(state), test_markers=collect_test_markers())
        Path(args.write_mapping).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        return 0

    if args.url:
        rendered = fetch_remote(args.url, args.format)
    else:
        from scenario_controls import describe_policy, policy_path, read_policy
        profile = args.profile
        source = None
        if profile == 'current':
            path = policy_path().resolve()
            try:
                state = read_policy(require_file=True)
            except FileNotFoundError:
                parser.error(f'No local policy file at {path}. Use --url for a running lab or --profile for a simulated preset.')
            profile = 'local'
            source = str(path)
        else:
            state = {'revision': 0, 'vulnerabilities': aisvs.profile_preset(profile)}
        markers = collect_test_markers() if args.include_tests else None
        report = aisvs.build_report(state, describe_policy(state), test_markers=markers, profile=profile, policy_source=source)
        if args.format == 'json':
            rendered = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
        elif args.format == 'markdown':
            rendered = aisvs.render_markdown(report)
        else:
            rendered = aisvs.render_csv(report)

    if args.output:
        Path(args.output).write_text(rendered, encoding='utf-8')
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
