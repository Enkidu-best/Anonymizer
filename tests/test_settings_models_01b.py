"""«_Общая база 01б», п. 1: settings.json keeps only what differs from the defaults; an empty model - the shared setting."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import settings as st  # noqa: E402


@pytest.fixture
def env(tmp_path, monkeypatch):
    shared = tmp_path / '.models.json'
    shared.write_text(json.dumps({'main': 'qwen3.5:9b'}), encoding='utf-8')
    monkeypatch.setenv('LLM_MODELS_FILE', str(shared))
    data = tmp_path / 'data'
    data.mkdir()
    old = st._path
    st.configure(data)
    yield data / 'settings.json', shared
    st._path = old


def _file(f):
    return json.loads(f.read_text(encoding='utf-8'))


def test_no_file(env):
    f, _ = env
    assert st.get()['llm_model'] == ''
    assert not f.exists()


def test_old_model_equal_to_shared_is_removed_once(env):
    f, _ = env
    f.write_text(json.dumps({'org_opf': 'never', 'use_llm': True, 'llm_model': 'qwen3.5:9b', 'retention_days': 30}),
                 encoding='utf-8')
    assert st.get()['llm_model'] == ''
    assert _file(f) == {'org_opf': 'never', 'use_llm': True, 'models_v': 1}   # retention_days 30 - default, not kept


def test_other_model_is_a_choice(env):
    f, shared = env
    f.write_text(json.dumps({'llm_model': 'qwen3:14b'}), encoding='utf-8')
    assert st.get()['llm_model'] == 'qwen3:14b'
    shared.write_text(json.dumps({'main': 'qwen3.5:4b'}), encoding='utf-8')
    assert st.get()['llm_model'] == 'qwen3:14b'
    assert _file(f) == {'llm_model': 'qwen3:14b', 'models_v': 1}


def test_choice_equal_to_shared_after_01b_is_kept_and_clearing_returns_to_shared(env):
    f, _ = env
    st.update({'llm_model': 'qwen3.5:9b'})
    assert st.get()['llm_model'] == 'qwen3.5:9b'           # chosen after 01b - stays across restarts
    st.update({'llm_model': ''})
    assert 'llm_model' not in _file(f)

