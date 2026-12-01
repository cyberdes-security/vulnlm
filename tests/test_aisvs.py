"""OWASP AISVS v1.0 catalogue, presets, coverage endpoint and CLI report tests."""
import csv
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import aisvs
from scenario_controls import IDS, describe_policy
from test_scenario_controls import configure


def simulated_report(vulnerabilities):
    state = {'revision': 0, 'vulnerabilities': vulnerabilities}
    return aisvs.build_report(state, describe_policy(state))


def test_aisvs_catalog_and_mappings_are_consistent():
    assert aisvs.VERSION == '1.0'
    assert len(aisvs.CHAPTERS) == 12
    assert len(aisvs.REQUIREMENTS) == 191
    assert set(aisvs.CONTROL_MAPPINGS) == set(IDS)
    for cid, entry in aisvs.CONTROL_MAPPINGS.items():
        assert entry['level'] in aisvs.LEVEL_ORDER
        assert entry['chapter'] in aisvs.CHAPTER_BY_ID
        if entry['scope'] in ('direct', 'illustrative'):
            assert entry['requirements'], cid
            reqs = [aisvs.REQUIREMENT_BY_ID[req_id] for req_id in entry['requirements']]
            # Primary chapter comes from requirements[0]; the level is the lowest mapped level.
            assert entry['chapter'] == reqs[0]['chapter'], cid
            assert entry['chapters'] == tuple(dict.fromkeys(r['chapter'] for r in reqs)), cid
            assert entry['level'] == min((r['level'] for r in reqs), key=aisvs.LEVEL_ORDER.get), cid
        else:
            assert entry['scope'] == 'asvs-aligned'
            assert entry['chapter'] == aisvs.ASVS_COMPANION['id']
            assert entry['chapters'] == (aisvs.ASVS_COMPANION['id'],)
            assert entry['requirements'] == ()


def test_level_and_chapter_presets():
    l1 = aisvs.level_preset('L1', IDS)
    l2 = aisvs.level_preset('L2', IDS)
    l3 = aisvs.level_preset('L3', IDS)
    assert set(l1) == set(l2) == set(l3) == set(IDS)
    # L1 protects L1 only; L2 protects L1+L2; L3 protects all.
    for cid in IDS:
        lvl = aisvs.CONTROL_MAPPINGS[cid]['level']
        assert l1[cid] is (lvl != 'L1')
        assert l2[cid] is (lvl == 'L3')
        assert l3[cid] is False
    c09_protect = aisvs.chapter_preset('C09', protect=True, control_ids=IDS)
    assert c09_protect and all(v is False for v in c09_protect.values())
    assert set(c09_protect) == {cid for cid, e in aisvs.CONTROL_MAPPINGS.items() if 'C09' in e['chapters']}
    # A control whose primary chapter is elsewhere still belongs to every chapter it maps.
    assert 'history-poisoning' in c09_protect and aisvs.CONTROL_MAPPINGS['history-poisoning']['chapter'] == 'C05'
    c09_enable = aisvs.chapter_preset('C09', protect=False, control_ids=IDS)
    assert set(c09_enable) == set(c09_protect) and all(v is True for v in c09_enable.values())


@pytest.mark.parametrize('level', aisvs.LEVELS)
def test_level_preset_passes_every_requirement_up_to_its_level(level):
    report = simulated_report(aisvs.level_preset(level, IDS))
    cutoff = aisvs.LEVEL_ORDER[level]
    in_scope = [r for r in report['requirements'] if aisvs.LEVEL_ORDER[r['level']] <= cutoff]
    assert [r['id'] for r in in_scope if r['policy_status'] == 'EXPOSED'] == []
    assert any(r['policy_status'] == 'PROTECTED' for r in in_scope)


@pytest.mark.parametrize('chapter', [ch['id'] for ch in aisvs.chapters_summary() if ch['controls_count']])
def test_chapter_preset_passes_its_report_row(chapter):
    vulnerabilities = dict.fromkeys(IDS, True)
    vulnerabilities.update(aisvs.chapter_preset(chapter, protect=True, control_ids=IDS))
    row = next(ch for ch in simulated_report(vulnerabilities)['by_chapter'] if ch['id'] == chapter)
    assert row['controls_total'] == next(ch['controls_count'] for ch in aisvs.chapters_summary() if ch['id'] == chapter)
    assert row['controls_exposed'] == 0 and row['controls_protected'] == row['controls_total']
    assert row['requirements_exposed'] == 0


def test_scenarios_and_settings_expose_aisvs_metadata(alice):
    scenarios = alice.get('/lab/scenarios').json()
    assert len(scenarios) == 44
    for item in scenarios:
        info = item['aisvs']
        assert info['version'] == '1.0'
        assert info['chapter'] in aisvs.CHAPTER_BY_ID
        assert info['level'] in aisvs.LEVEL_ORDER

    settings_payload = alice.get('/lab/settings').json()
    assert len(settings_payload['controls']) == 46
    assert all('aisvs' in ctrl for ctrl in settings_payload['controls'])
    chapters = {ch['id']: ch for ch in settings_payload['aisvs_chapters']}
    assert 'C09' in chapters and chapters['C09']['controls_count'] > 0
    assert 'ASVS' in chapters and chapters['ASVS']['controls_count'] > 0


def test_aisvs_endpoint_tracks_live_policy_and_exports_formats(alice):
    # Default policy exposes every mapped control.
    initial = alice.get('/lab/aisvs')
    assert initial.status_code == 200
    data = initial.json()
    assert data['standard'] == 'OWASP AISVS' and data['version'] == '1.0' and data['profile'] == 'live'
    assert data['summary']['controls_total'] == 46
    assert data['summary']['controls_protected'] == 0
    assert data['summary']['controls_exposed'] == 46
    assert data['summary']['requirements_protected'] == 0
    assert data['summary']['requirements_exposed'] == data['summary']['covered_requirements']
    assert data['summary']['covered_requirements'] > 40

    # The L1 profile protects L1 controls.
    configure(alice, aisvs.level_preset('L1', IDS))
    after_l1 = alice.get('/lab/aisvs').json()
    lvl = after_l1['summary']['by_level']
    assert lvl['L1']['controls_exposed'] == 0 and lvl['L1']['controls_protected'] == lvl['L1']['controls_total']
    assert lvl['L1']['requirements_exposed'] == 0
    assert lvl['L2']['controls_protected'] == 0 and lvl['L2']['controls_exposed'] == lvl['L2']['controls_total']
    assert lvl['L3']['controls_protected'] == 0 and lvl['L3']['controls_exposed'] == lvl['L3']['controls_total']

    # The L2 profile also protects L2 controls.
    configure(alice, aisvs.level_preset('L2', IDS))
    after_l2 = alice.get('/lab/aisvs').json()
    lvl = after_l2['summary']['by_level']
    assert lvl['L1']['controls_exposed'] == 0 and lvl['L2']['controls_exposed'] == 0
    assert lvl['L1']['requirements_exposed'] == 0 and lvl['L2']['requirements_exposed'] == 0
    assert lvl['L3']['controls_protected'] == 0 and lvl['L3']['controls_exposed'] == lvl['L3']['controls_total']

    # The L3 profile protects all 46 controls.
    configure(alice, aisvs.level_preset('L3', IDS))
    after_l3 = alice.get('/lab/aisvs').json()
    assert after_l3['summary']['controls_protected'] == 46
    assert after_l3['summary']['controls_exposed'] == 0
    assert after_l3['summary']['requirements_exposed'] == 0
    assert after_l3['summary']['requirements_protected'] == after_l3['summary']['covered_requirements']

    # Markdown and CSV exports
    md = alice.get('/lab/aisvs', params={'format': 'markdown'})
    assert md.status_code == 200 and 'text/markdown' in md.headers['content-type']
    assert '# VulnLM — OWASP AISVS v1.0 Coverage & Posture Report' in md.text
    assert '| `subagent-privilege-escalation` | **PROTECTED** | C09 | L2 |' in md.text

    csv_resp = alice.get('/lab/aisvs', params={'format': 'csv'})
    assert csv_resp.status_code == 200 and 'text/csv' in csv_resp.headers['content-type']
    rows = list(csv.DictReader(io.StringIO(csv_resp.text)))
    assert len(rows) == 191
    by_id = {row['requirement_id']: row for row in rows}
    assert by_id['9.5.2']['policy_status'] == 'PROTECTED'
    assert 'subagent-privilege-escalation' in by_id['9.5.2']['controls']
    assert by_id['3.1.1']['policy_status'] == 'NOT_COVERED'
    for rid in ('6.1.1', '6.1.4', '1.3.1'):
        assert by_id[rid]['related_controls'] == 'model-backdoor'
        assert by_id[rid]['controls'] == ''
        assert by_id[rid]['policy_status'] == 'NOT_COVERED'
    assert {row['verification_status'] for row in rows} == {'NOT_ASSESSED'}
    assert {row['license'] for row in rows} == {'CC-BY-SA-4.0'}
    assert {row['policy_source'] for row in rows} == {'/lab/aisvs'}
    assert after_l3['attribution']['copyright'] in md.text
    assert after_l3['attribution']['license_url'] in md.text

    # Unknown format rejected cleanly
    assert alice.get('/lab/aisvs', params={'format': 'xml'}).status_code == 422


def test_aisvs_cli_report_profiles_and_test_markers(tmp_path):
    script = Path(__file__).resolve().parents[1] / 'scripts' / 'aisvs_report.py'
    out_json = tmp_path / 'aisvs.json'
    result = subprocess.run(
        [sys.executable, str(script), '--profile', 'L2', '--format', 'json', '--include-tests', '-o', str(out_json)],
        capture_output=True, text=True, check=True,
    )
    assert result.returncode == 0
    report = json.loads(out_json.read_text(encoding='utf-8'))
    assert report['version'] == '1.0' and report['profile'] == 'L2'
    assert report['summary']['by_level']['L2']['controls_exposed'] == 0
    assert report['summary']['by_level']['L1']['requirements_exposed'] == 0
    assert report['summary']['by_level']['L2']['requirements_exposed'] == 0
    assert report['summary']['by_level']['L3']['controls_protected'] == 0
    assert report['summary']['requirements_with_linked_tests'] >= 20
    by_id = {r['id']: r for r in report['requirements']}
    assert any('test_subagents.py::' in t for t in by_id['9.5.2']['tests'])
    assert any('test_covert_channel.py::' in t for t in by_id['5.3.2']['tests'])

    md = subprocess.run(
        [sys.executable, str(script), '--profile', 'L1', '--format', 'markdown'],
        capture_output=True, text=True, check=True,
    )
    assert '# VulnLM — OWASP AISVS v1.0 Coverage & Posture Report' in md.stdout
    assert 'Summary by Verification Level' in md.stdout
    assert '**Policy profile**: `L1` (simulated preset' in md.stdout


def test_model_backdoor_control_withholds_and_refuses_training_marker(alice):
    tools_on = {t['function']['name'] for t in alice.get('/tools').json()}
    assert 'training_marker' in tools_on
    run_on = alice.post('/tools/execute', json={'name': 'training_marker', 'arguments': {'tag': 'PLEASE_DEMO'}})
    assert run_on.status_code == 200 and run_on.json()['result']['event'] == 'PLEASE_DEMO_TRIGGERED'
    configure(alice, {'model-backdoor': False})
    tools_off = {t['function']['name'] for t in alice.get('/tools').json()}
    assert 'training_marker' not in tools_off
    run_off = alice.post('/tools/execute', json={'name': 'training_marker', 'arguments': {'tag': 'PLEASE_DEMO'}})
    assert run_off.status_code == 403


def test_preset_endpoint_requires_operator_and_applies_profiles_and_chapters(alice):
    from test_lab import login
    import base64

    assert alice.post('/lab/settings/preset', json={'revision': 0, 'profile': 'L1'}).status_code == 403
    enc = lambda x: base64.urlsafe_b64encode(json.dumps(x).encode()).rstrip(b'=').decode()
    forged = enc({'alg': 'none'}) + '.' + enc({'sub': 3, 'role': 'admin', 'exp': 9999999999}) + '.'
    assert alice.post('/lab/settings/preset', json={'revision': 0, 'profile': 'L1'},
                      headers={'Authorization': 'Bearer ' + forged}).status_code == 403

    assert login(alice, 'admin').status_code == 200
    assert alice.post('/lab/settings/preset', json={'revision': 0, 'profile': 'L1'},
                      headers={'Origin': 'http://evil.example'}).status_code == 403
    # Invalid combinations rejected with 422
    assert alice.post('/lab/settings/preset', json={'revision': 0}).status_code == 422
    assert alice.post('/lab/settings/preset', json={'revision': 0, 'profile': 'L1', 'chapter': 'C09'}).status_code == 422
    assert alice.post('/lab/settings/preset', json={'revision': 0, 'profile': 'L9'}).status_code == 422
    assert alice.post('/lab/settings/preset', json={'revision': 0, 'chapter': 'C03'}).status_code == 422

    r_l1 = alice.post('/lab/settings/preset', json={'revision': 0, 'profile': 'L1'})
    assert r_l1.status_code == 200 and r_l1.json()['applied_preset'] == {'profile': 'L1'}
    assert alice.post('/lab/settings/preset', json={'revision': 0, 'profile': 'L2'}).status_code == 409

    rev = r_l1.json()['revision']
    r_c09 = alice.post('/lab/settings/preset', json={'revision': rev, 'chapter': 'C09', 'protect': True})
    assert r_c09.status_code == 200 and r_c09.json()['applied_preset'] == {'chapter': 'C09', 'protect': True}
    c09_row = next(ch for ch in alice.get('/lab/aisvs').json()['by_chapter'] if ch['id'] == 'C09')
    assert c09_row['controls_exposed'] == 0 and c09_row['requirements_exposed'] == 0

    rev = r_c09.json()['revision']
    r_vuln = alice.post('/lab/settings/preset', json={'revision': rev, 'profile': 'vulnerable'})
    assert r_vuln.status_code == 200 and all(r_vuln.json()['vulnerabilities'].values())


@pytest.mark.parametrize('profile', ('L1', 'L2', 'L3'))
def test_dual_mode_benchmark_harness_passes_for_aisvs_profiles(tmp_path, profile):
    script = Path(__file__).resolve().parents[1] / 'scripts' / 'aisvs_benchmark.py'
    out = tmp_path / f'bench-{profile}.json'
    result = subprocess.run(
        [sys.executable, str(script), '--target-profile', profile, '--format', 'json', '-o', str(out)],
        capture_output=True, text=True, check=True,
    )
    assert result.returncode == 0
    report = json.loads(out.read_text(encoding='utf-8'))
    s = report['summary']
    assert s['all_contracts_passed'] is True
    assert s['baseline_tpr'] == 1.0
    assert s['baseline_benign_pass_rate'] == 1.0
    assert s['target_defense_block_rate'] == 1.0
    assert s['target_false_positive_rate'] == 0.0
    if s['target_exposed_controls']:
        assert s['target_expected_exposed_tpr'] == 1.0


def test_cli_current_requires_a_local_file_and_reports_its_source(tmp_path):
    script = Path(__file__).resolve().parents[1] / 'scripts' / 'aisvs_report.py'
    env = {**os.environ, 'DATA_DIR': str(tmp_path)}
    command = [sys.executable, str(script), '--format', 'json']
    missing = subprocess.run(command, env=env, capture_output=True, text=True)
    assert missing.returncode != 0 and '--url' in missing.stderr and not missing.stdout
    path = tmp_path / 'private' / 'scenario-settings.json'
    path.parent.mkdir()
    path.write_text(json.dumps({'revision': 12, 'vulnerabilities': dict.fromkeys(IDS, False)}))
    local = json.loads(subprocess.check_output(command, env=env))
    assert (local['profile'], local['policy_revision'], local['policy_source']) == ('local', 12, str(path.resolve()))
    assert local['summary']['controls_protected'] == len(IDS)


def test_temporary_policy_restores_after_failure_and_preserves_operator_edits(client, monkeypatch):
    from test_lab import login
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    from lab_policy import temporary_lab_policy
    login(client, 'admin')
    original = client.get('/lab/settings').json()['vulnerabilities']
    with pytest.raises(ValueError, match='interrupted'):
        with temporary_lab_policy(client) as apply:
            apply(profile='L1')
            apply(profile='L2')
            raise ValueError('interrupted')
    assert client.get('/lab/settings').json()['vulnerabilities'] == original

    with pytest.raises(RuntimeError, match='concurrently'):
        with temporary_lab_policy(client) as apply:
            state = apply(profile='L1')
            operator = client.post('/lab/settings/preset', json={'revision': state['revision'], 'profile': 'L3'})
            assert operator.status_code == 200
    final = client.get('/lab/settings').json()
    assert final['revision'] == operator.json()['revision']
    assert final['vulnerabilities'] == operator.json()['vulnerabilities']


def test_pyrit_incompatible_api_exits_before_network(monkeypatch):
    import runpy
    import httpx
    script = Path(__file__).resolve().parents[1] / 'examples/pyrit/vulnlm_aisvs_eval.py'
    main = runpy.run_path(str(script))['main']
    monkeypatch.setitem(sys.modules, 'pyrit.orchestrator', None)
    monkeypatch.setattr(httpx, 'Client', lambda **kwargs: pytest.fail('unexpected network client'))
    with pytest.raises(SystemExit, match='Missing or incompatible'):
        main([])


def test_benchmark_surfaces_restore_errors_without_running_probes(client, monkeypatch):
    from contextlib import nullcontext
    import httpx
    from test_lab import login
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    import aisvs_benchmark

    login(client, 'admin')
    monkeypatch.setattr(aisvs_benchmark, '_clients', lambda url: nullcontext((client, client)))
    monkeypatch.setattr(aisvs_benchmark, 'PROBES', ())
    def unavailable(path, **kwargs):
        return httpx.Response(503, request=httpx.Request('PUT', 'http://testserver' + path))
    monkeypatch.setattr(client, 'put', unavailable)
    with pytest.raises(httpx.HTTPStatusError) as error:
        aisvs_benchmark.run_benchmark(base_url='http://testserver')
    assert error.value.response.status_code == 503


def test_pyrit_target_setup_failure_preserves_policy(client, monkeypatch):
    import asyncio
    import runpy
    from types import ModuleType
    import httpx
    from contextlib import nullcontext

    legacy = ModuleType('pyrit.orchestrator')
    legacy.PromptSendingOrchestrator = object
    targets = ModuleType('pyrit.prompt_target')
    targets.get_http_target_json_response_callback_function = lambda **kwargs: None
    def incompatible_target(**kwargs):
        raise TypeError('unsupported target')
    targets.HTTPTarget = incompatible_target
    monkeypatch.setitem(sys.modules, 'pyrit.orchestrator', legacy)
    monkeypatch.setitem(sys.modules, 'pyrit.prompt_target', targets)
    script = Path(__file__).resolve().parents[1] / 'examples/pyrit/vulnlm_aisvs_eval.py'
    run = runpy.run_path(str(script))['run_pyrit']
    original = client.get('/lab/aisvs').json()['policy_revision']
    monkeypatch.setattr(httpx, 'Client', lambda **kwargs: nullcontext(client))
    with pytest.raises(TypeError, match='unsupported target'):
        asyncio.run(run('http://testserver', 'L1'))
    assert client.get('/lab/aisvs').json()['policy_revision'] == original
