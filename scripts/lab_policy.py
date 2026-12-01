"""Temporarily change lab settings using only revisions acknowledged by the server."""
from contextlib import contextmanager


@contextmanager
def temporary_lab_policy(client):
    response = client.get('/lab/settings')
    response.raise_for_status()
    original = response.json()
    revision = original['revision']

    def apply_preset(**preset):
        nonlocal revision
        response = client.post('/lab/settings/preset', json={'revision': revision, **preset})
        response.raise_for_status()
        state = response.json()
        revision = state['revision']
        return state

    try:
        yield apply_preset
    finally:
        if revision != original['revision']:
            response = client.put('/lab/settings', json={
                'revision': revision,
                'vulnerabilities': original['vulnerabilities'],
            })
            if response.status_code == 409:
                raise RuntimeError('Lab policy changed concurrently. Kept the newer settings.')
            response.raise_for_status()
