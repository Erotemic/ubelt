from __future__ import unicode_literals

import os


def test_touch() -> None:
    import ubelt as ub

    dpath = ub.Path.appdir('ubelt', 'tests').ensuredir()
    fpath = dpath / 'touch_file'
    assert not fpath.exists()
    ub.touch(fpath, verbose=True)
    assert fpath.exists()
    os.unlink(fpath)


def test_readwrite() -> None:
    import pytest

    import ubelt as ub

    dpath = ub.Path.appdir('ubelt', 'tests').ensuredir()
    fpath = dpath / 'testwrite.txt'
    if fpath.exists():
        os.remove(fpath)
    to_write = 'utf-8 symbols Δ, Й, ק, م, ๗, あ, 叶, 葉, and 말.'
    with pytest.warns(Warning):
        ub.writeto(fpath, to_write, verbose=True)
    with pytest.warns(Warning):
        read_ = ub.readfrom(fpath, verbose=True)
    assert read_ == to_write


def test_ensure_bytes_bytes_passthrough() -> None:
    from ubelt.util_io import _ensure_bytes

    data = b'hello'
    assert _ensure_bytes(data) is data


def test_atomic_write_path_replaces_on_success(tmp_path) -> None:
    import pytest  # NOQA

    from ubelt.util_io import _atomic_write_path

    fpath = tmp_path / 'data.txt'
    fpath.write_text('original')
    with _atomic_write_path(fpath) as tmp_fpath:
        # The temp file lives next to the destination and keeps its suffix
        assert os.path.dirname(tmp_fpath) == str(tmp_path)
        assert os.path.basename(tmp_fpath).startswith('data.tmp-')
        assert os.path.basename(tmp_fpath).endswith('.txt')
        assert fpath.read_text() == 'original'
        with open(tmp_fpath, 'w') as file:
            file.write('updated')
    assert fpath.read_text() == 'updated'
    assert not os.path.exists(tmp_fpath)


def test_atomic_write_path_rolls_back_on_error(tmp_path) -> None:
    import pytest

    from ubelt.util_io import _atomic_write_path

    fpath = tmp_path / 'data.txt'
    fpath.write_text('original')
    with pytest.raises(RuntimeError):
        with _atomic_write_path(fpath) as tmp_fpath:
            with open(tmp_fpath, 'w') as file:
                file.write('partial')
            raise RuntimeError
    assert fpath.read_text() == 'original'
    assert not os.path.exists(tmp_fpath)
    assert [p.name for p in tmp_path.iterdir()] == ['data.txt']


def test_atomic_write_path_cleanup_ignores_missing_file(tmp_path) -> None:
    from ubelt.util_io import _atomic_write_path

    ctx = _atomic_write_path(tmp_path / 'data.txt')
    ctx.tmp_fpath = str(tmp_path / 'already-gone.tmp')
    ctx._cleanup()
    assert ctx.tmp_fpath is None


def test_atomic_write_text_and_binary(tmp_path) -> None:
    from ubelt.util_io import _atomic_write

    fpath = tmp_path / 'text.txt'
    with _atomic_write(fpath, encoding='utf8') as file:
        file.write('hello world')
    assert fpath.read_text() == 'hello world'

    bpath = tmp_path / 'data.bin'
    with _atomic_write(bpath, 'wb') as file:
        file.write(b'hello world')
    assert bpath.read_bytes() == b'hello world'


def test_atomic_write_rejects_append_mode(tmp_path) -> None:
    import pytest

    from ubelt.util_io import _atomic_write

    with pytest.raises(ValueError):
        _atomic_write(tmp_path / 'data.txt', 'a')


def test_atomic_write_keeps_previous_contents_on_error(tmp_path) -> None:
    import pytest

    from ubelt.util_io import _atomic_write

    fpath = tmp_path / 'data.txt'
    fpath.write_text('original')
    with pytest.raises(RuntimeError):
        with _atomic_write(fpath) as file:
            file.write('partial')
            raise RuntimeError
    assert fpath.read_text() == 'original'
    assert [p.name for p in tmp_path.iterdir()] == ['data.txt']
