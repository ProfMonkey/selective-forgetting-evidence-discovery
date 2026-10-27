import pytest


def test_relative_repo_log_copy_resolves_parent_and_preserves_bytes(tmp_path,monkeypatch):
    from scripts.search_runtime_modes_package import copy_test_logs
    repo=tmp_path/'repo';repo.mkdir();monkeypatch.chdir(repo)
    original=tmp_path/'runtime-modes-original.log';original.write_bytes(b'original raw bytes\n')
    found=copy_test_logs('.')
    target=repo/'artifacts/search-runtime-modes-20261027/test-logs'/original.name
    assert found==[original] and target.read_bytes()==original.read_bytes()
    copy_test_logs('.')
    original.write_bytes(b'changed')
    with pytest.raises(ValueError,match='REFUSE_LOG_OVERWRITE'):copy_test_logs('.')
    assert target.read_bytes()==b'original raw bytes\n'


def test_dependency_metadata_uses_real_manifest_filenames(tmp_path):
    from scripts.search_runtime_modes_package import metadata_files
    for name in ['pyproject.toml','README.md','requirements-preparation.lock','requirements-followup-tests.txt']:
        (tmp_path/name).write_text(name)
    found={p.name for p in metadata_files(tmp_path)}
    assert found=={'pyproject.toml','README.md','requirements-preparation.lock','requirements-followup-tests.txt'}
    assert 'requirements-test.lock' not in found
