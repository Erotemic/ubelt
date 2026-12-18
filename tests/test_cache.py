from __future__ import annotations

import typing
from os.path import exists

import pytest

import ubelt as ub


def test_noexist_meta_clear() -> None:
    """
    What no errors happen when an external processes removes meta
    """

    def func() -> str:
        return 'expensive result'

    cacher = ub.Cacher('name', 'params', verbose=10)
    cacher.clear()

    cacher.ensure(func)

    data_fpath = cacher.get_fpath()
    meta_fpath = data_fpath + '.meta'
    assert exists(data_fpath)
    assert exists(meta_fpath)

    ub.delete(meta_fpath)
    assert not exists(meta_fpath)
    cacher.clear()

    assert not exists(meta_fpath)
    assert not exists(data_fpath)


def test_clear_quiet() -> None:
    """
    What no errors happen when an external processes removes meta
    """

    def func() -> str:
        return 'expensive result'

    cacher = ub.Cacher('name', 'params', verbose=0)
    cacher.clear()
    cacher.clear()
    cacher.ensure(func)
    cacher.clear()


def test_corrupt() -> None:
    """
    What no errors happen when an external processes removes meta

    python ubelt/tests/test_cache.py test_corrupt
    """

    def func() -> list[str]:
        return ['expensive result']

    cacher = ub.Cacher('name', 'params', verbose=10)
    cacher.clear()

    data = cacher.ensure(func)

    data2 = cacher.tryload()

    assert data2 == data

    # Overwrite the data with junk
    with open(cacher.get_fpath(), 'wb') as file:
        file.write(''.encode('utf8'))

    assert cacher.tryload() is None
    with pytest.raises(IOError):
        cacher.load()

    assert cacher.tryload() is None
    with open(cacher.get_fpath(), 'wb') as file:
        file.write(':junkdata:'.encode('utf8'))
    with pytest.raises(Exception):
        cacher.load()


def _setup_corrupt_cacher(verbose: int = 0) -> typing.Any:
    def func() -> list[str]:
        return ['expensive result']

    cacher = ub.Cacher('name', 'params', verbose=verbose)
    cacher.clear()
    cacher.ensure(func)
    # Write junk data that will cause a non-io error
    with open(cacher.get_fpath(), 'wb') as file:
        file.write(':junkdata:'.encode('utf8'))
    with pytest.raises(Exception):
        assert cacher.tryload(on_error='raise')
    assert exists(cacher.get_fpath())
    return cacher


def test_onerror_clear() -> None:
    cacher = _setup_corrupt_cacher()
    assert cacher.tryload(on_error='clear') is None
    assert not exists(cacher.get_fpath())
    cacher.clear()


def test_onerror_raise() -> None:
    cacher = _setup_corrupt_cacher(verbose=1)
    with pytest.raises(Exception):
        assert cacher.tryload(on_error='raise')
    assert exists(cacher.get_fpath())
    cacher.clear()


def test_onerror_bad_method() -> None:
    cacher = _setup_corrupt_cacher()
    assert exists(cacher.get_fpath())
    with pytest.raises(KeyError):
        assert cacher.tryload(on_error='doesnt exist')
    assert exists(cacher.get_fpath())
    cacher.clear()


def test_cache_hit() -> None:
    cacher = ub.Cacher('name', 'params', verbose=2)
    cacher.clear()
    assert not cacher.exists()
    cacher.save(['some', 'data'])
    assert cacher.exists()
    data = cacher.load()
    assert data == ['some', 'data']


def test_disable() -> None:
    """
    What no errors happen when an external processes removes meta
    """
    nonlocal_var = [0]

    def func() -> list[str]:
        nonlocal_var[0] += 1
        return ['expensive result']

    cacher = ub.Cacher('name', 'params', verbose=10, enabled=False)

    assert nonlocal_var[0] == 0
    cacher.ensure(func)
    assert nonlocal_var[0] == 1
    cacher.ensure(func)
    assert nonlocal_var[0] == 2
    cacher.ensure(func)

    with pytest.raises(IOError):
        cacher.load()

    assert cacher.tryload() is None


def test_disabled_cache_stamp() -> None:
    stamp = ub.CacheStamp('foo', 'bar', enabled=False)
    assert stamp.expired() == 'disabled', (
        'disabled cache stamps are always expired'
    )


def test_cache_depends() -> None:
    """
    What no errors happen when an external processes removes meta
    """
    cacher = ub.Cacher(
        'name', depends=['a', 'b', 'c'], verbose=10, enabled=False
    )
    cfgstr = cacher._rectify_cfgstr()
    assert cfgstr.startswith('8a82eef87cb905220841f95')


def test_cache_cfgstr_removed() -> None:
    # cfgstr was removed at 1.5.0 in favor of depends.
    with pytest.raises(TypeError):
        ub.Cacher('name', cfgstr='abc')  # type: ignore[call-arg]
    cacher = ub.Cacher('name', depends='abc')
    assert cacher.depends == 'abc'
    assert cacher._rectify_cfgstr() == 'abc'


def test_cache_stamp_rejects_nonstring_hasher() -> None:
    import hashlib

    with pytest.raises(TypeError, match='hasher must be a string'):
        ub.CacheStamp('bad-hasher', dpath='.', hasher=hashlib.md5())  # type: ignore[arg-type]


def test_cache_stamp_with_hash() -> None:
    dpath = ub.Path.appdir('ubelt/tests/test-cache-stamp-with-hash')
    for verbose in [0, 1]:
        dpath.delete().ensuredir()
        fpath = dpath / 'result.txt'
        fpath.write_text('hello')
        expected_hash = ub.hash_file(fpath, hasher='sha256')
        unexpected_hash = 'fdsfdsafds'
        stamp = ub.CacheStamp(
            'foo.stamp',
            dpath=dpath,
            product=[fpath],
            depends='nodep',
            hash_prefix=unexpected_hash,
            verbose=verbose,
            hasher='sha256',
            ext='.json',
        )
        assert not exists(stamp.cacher.get_fpath())
        with pytest.raises(RuntimeError):
            stamp.renew()
        assert not exists(stamp.cacher.get_fpath())
        # Fix the expected hash and now renew should work
        stamp.hash_prefix = expected_hash
        stamp.renew()
        assert exists(stamp.cacher.get_fpath())
        assert not stamp.expired()

        # But change it back, and we will be expired
        stamp.hash_prefix = unexpected_hash
        assert stamp.expired() == 'hash_prefix_mismatch'

        # Then change it back, and we are ok
        stamp.hash_prefix = expected_hash
        assert not stamp.expired()

        # Corrupt the file and check for hash diff
        # (need to disable mtime check for this to always work)
        stamp._expire_checks['mtime'] = False
        fpath.write_text('jello')
        assert stamp.expired() == 'hash_diff'

        # Disabling the hash check makes us rely on size / mtime, but is faster
        stamp._expire_checks['hash'] = False
        assert not stamp.expired()



def test_cacher_save_is_atomic(tmp_path) -> None:
    """
    A save that stops part way through must not damage the existing cache.

    The data file is written through a temporary file and moved into place, so
    a reader never loads a half-written pickle and a failed save leaves the
    previous cache intact (see #163).
    """
    import pickle

    cacher = ub.Cacher('atomic_save', 'params', dpath=tmp_path, verbose=0)
    cacher.save({'old': 1})
    assert cacher.tryload() == {'old': 1}

    class Boom(Exception):
        pass

    real_dump = pickle.dump

    def broken_dump(obj, file, **kwargs):
        file.write(b'a partial pickle')
        raise Boom()

    pickle.dump = broken_dump
    try:
        with pytest.raises(Boom):
            cacher.save({'new': 2})
    finally:
        pickle.dump = real_dump

    # The previous cache is still readable and nothing is left behind.
    assert cacher.tryload() == {'old': 1}
    leftovers = [p.name for p in tmp_path.iterdir() if '.tmp-' in p.name]
    assert leftovers == []

    # A normal save still lands at the expected path.
    cacher.save({'new': 2})
    assert cacher.tryload() == {'new': 2}
