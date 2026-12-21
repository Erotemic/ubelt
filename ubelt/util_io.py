"""
Functions for reading and writing files on disk.

:func:`writeto` and :func:`readfrom` wrap ``open().write()`` and
``open().read()`` and primarily serve to indicate that the type of data being
written and read is unicode text.

:func:`delete` wraps :func:`os.unlink` and :func:`shutil.rmtree` and does not
throw an error if the file or directory does not exist. It also contains
workarounds for win32 issues with :mod:`shutil`.
"""

from __future__ import annotations

import os
import sys
import tempfile
import typing
from contextlib import ExitStack
from os.path import exists
from types import TracebackType

PathType = typing.TypeVar('PathType', bound=typing.Union[str, os.PathLike])

__all__ = [
    'readfrom',
    'writeto',
    'touch',
    'delete',
]


def writeto(
    fpath: str | os.PathLike,
    to_write: str,
    aslines: bool = False,
    verbose: int | None = None,
) -> None:
    r"""
    Writes (utf8) text to a file.

    Args:
        fpath (str | PathLike): file path
        to_write (str): text to write (must be unicode text)
        aslines (bool): if True to_write is assumed to be a list of lines
        verbose (int | None): verbosity flag

    Note:
        In CPython you may want to use ``open(<fpath>).write(<to_write>)``
        instead.  This function exists as a convenience for writing in Python2.
        After 2020-01-01, we may consider deprecating the function.

        NOTE: In PyPy ``open(<fpath>).write(<to_write>)`` does not work. See
        `https://pypy.org/compat.html`. This is an argument for keeping this
        function.

        NOTE: With modern versions of Python, it is generally recommend to use
        :func:`pathlib.Path.write_text` instead. Although there does seem to be
        some corner case this handles better on win32, so maybe useful?

    Example:
        >>> import ubelt as ub
        >>> import os
        >>> from os.path import exists
        >>> dpath = ub.Path.appdir('ubelt').ensuredir()
        >>> fpath = dpath + '/' + 'testwrite.txt'
        >>> if exists(fpath):
        >>>     os.remove(fpath)
        >>> to_write = 'utf-8 symbols Δ, Й, ק, م, ๗, あ, 叶, 葉, and 말.'
        >>> ub.writeto(fpath, to_write)
        >>> read_ = ub.readfrom(fpath)
        >>> print('read_    = ' + read_)
        >>> print('to_write = ' + to_write)
        >>> assert read_ == to_write

    Example:
        >>> import ubelt as ub
        >>> import os
        >>> from os.path import exists
        >>> dpath = ub.Path.appdir('ubelt').ensuredir()
        >>> fpath = dpath + '/' + 'testwrite2.txt'
        >>> if exists(fpath):
        >>>     os.remove(fpath)
        >>> to_write = ['a\n', 'b\n', 'c\n', 'd\n']
        >>> ub.writeto(fpath, to_write, aslines=True)
        >>> read_ = ub.readfrom(fpath, aslines=True)
        >>> print('read_    = {}'.format(read_))
        >>> print('to_write = {}'.format(to_write))
        >>> assert read_ == to_write

    Example:
        >>> # With modern Python, use pathlib.Path (or ub.Path) instead
        >>> import ubelt as ub
        >>> dpath = ub.Path.appdir('ubelt/tests/io').ensuredir()
        >>> fpath = (dpath / 'test_file.txt').delete()
        >>> to_write = 'utf-8 symbols Δ, Й, ק, م, ๗, あ, 叶, 葉, and 말.'
        >>> ub.writeto(fpath, to_write)
        >>> fpath.write_bytes(to_write.encode('utf8'))
        >>> assert fpath.read_bytes().decode('utf8') == to_write
    """
    if verbose:
        print('Writing to text file: %r ' % (fpath,))

    from ubelt import schedule_deprecation

    schedule_deprecation(
        modname='ubelt',
        name='writeto',
        type='function',
        migration='use ubelt.Path(...).write_text() instead',
        deprecate='1.2.0',
        error='2.0.0',
        remove='2.1.0',
    )

    with open(fpath, 'wb') as file:
        if aslines:
            to_write_lines = map(_ensure_bytes, to_write)
            file.writelines(to_write_lines)
        else:
            # convert to bytes for writing
            bytes = _ensure_bytes(to_write)
            file.write(bytes)


def _ensure_bytes(text: str | bytes) -> bytes:
    """Ensure text is in a suitable format for writing."""
    if isinstance(text, bytes):
        return text
    return text.encode('utf8')


@typing.overload
def readfrom(
    fpath: str | os.PathLike,
    aslines: typing.Literal[False] = False,
    errors: str = 'replace',
    verbose: int | None = None,
) -> str: ...


@typing.overload
def readfrom(
    fpath: str | os.PathLike,
    aslines: typing.Literal[True],
    errors: str = 'replace',
    verbose: int | None = None,
) -> list[str]: ...


@typing.overload
def readfrom(
    fpath: str | os.PathLike,
    aslines: bool,
    errors: str = 'replace',
    verbose: int | None = None,
) -> str | list[str]: ...


def readfrom(
    fpath: str | os.PathLike,
    aslines: bool = False,
    errors: str = 'replace',
    verbose: int | None = None,
) -> str | list[str]:
    """
    Reads (utf8) text from a file.

    Note:
        You probably should use ``ub.Path(<fpath>).read_text()`` instead.
        This function exists as a convenience for writing in Python2. After
        2020-01-01, we may consider deprecating the function.

    Args:
        fpath (str | PathLike): file path
        aslines (bool): if True returns list of lines
        errors (str): how to handle decoding errors
        verbose (int | None): verbosity flag

    Returns:
        str: text from fpath (this is unicode)
    """
    if verbose:
        print('Reading text file: %r ' % (fpath,))
    if not exists(fpath):
        raise IOError('File %r does not exist' % (fpath,))
    from ubelt import schedule_deprecation

    schedule_deprecation(
        modname='ubelt',
        name='readfrom',
        type='function',
        migration='use ubelt.Path(...).read_text() instead',
        deprecate='1.2.0',
        error='2.0.0',
        remove='2.1.0',
    )
    text: str | list[str]
    with open(fpath, 'rb') as file:
        if aslines:
            text = [
                line.decode('utf8', errors=errors) for line in file.readlines()
            ]
            if sys.platform.startswith('win32'):  # nocover
                # fix line endings on windows
                text = [
                    line[:-2] + '\n' if line.endswith('\r\n') else line
                    for line in text
                ]
        else:
            text = file.read().decode('utf8', errors=errors)
    return text


def touch(
    fpath: PathType,
    mode: int = 0o666,
    dir_fd: int | None = None,
    verbose: int = 0,
    **kwargs: typing.Any,
) -> PathType:
    """
    change file timestamps

    Works like the touch unix utility

    Args:
        fpath (str | PathLike): name of the file
        mode (int): file permissions (python3 and unix only)
        dir_fd (int | None): optional directory file descriptor. If
            specified, fpath is interpreted as relative to this descriptor
            (python 3 only).
        verbose (int): verbosity
        **kwargs : extra args passed to :func:`os.utime` (python 3 only).

    Returns:
        str | PathLike: path to the file

    References:
        .. [SO_1158076] https://stackoverflow.com/questions/1158076/implement-touch-using-python

    Example:
        >>> import ubelt as ub
        >>> from os.path import join
        >>> dpath = ub.Path.appdir('ubelt').ensuredir()
        >>> fpath = join(dpath, 'touch_file')
        >>> assert not exists(fpath)
        >>> ub.touch(fpath)
        >>> assert exists(fpath)
        >>> os.unlink(fpath)
    """
    if verbose:
        print('Touching file {}'.format(fpath))
    flags = os.O_CREAT | os.O_APPEND
    with os.fdopen(os.open(fpath, flags=flags, mode=mode, dir_fd=dir_fd)) as f:
        os.utime(
            f.fileno() if os.utime in os.supports_fd else fpath,
            dir_fd=None if os.supports_fd else dir_fd,
            **kwargs,
        )
    return fpath


def delete(path: str | os.PathLike, verbose: bool | int = False) -> None:
    """
    Removes a file or recursively removes a directory.
    If a path does not exist, then this is does nothing.

    Args:
        path (str | PathLike): file or directory to remove

        verbose (bool): if True prints what is being done

    SeeAlso:
        `send2trash <https://github.com/hsoft/send2trash>`_ -
            A cross-platform Python package for sending files to the trash
            instead of irreversibly deleting them.

        :func:`ubelt.util_path.Path.delete`

    Notes:
        This can call :func:`os.unlink`, :func:`os.rmdir`, or
        :func:`shutil.rmtree`, depending on what ``path`` references on the
        filesystem. (On windows may also call a custom
        :func:`ubelt._win32_links._win32_rmtree`).

    Example:
        >>> import ubelt as ub
        >>> from os.path import join
        >>> base = ub.Path.appdir('ubelt', 'delete_test').ensuredir()
        >>> dpath1 = ub.ensuredir(join(base, 'dir'))
        >>> ub.ensuredir(join(base, 'dir', 'subdir'))
        >>> ub.touch(join(base, 'dir', 'to_remove1.txt'))
        >>> fpath1 = join(base, 'dir', 'subdir', 'to_remove3.txt')
        >>> fpath2 = join(base, 'dir', 'subdir', 'to_remove2.txt')
        >>> ub.touch(fpath1)
        >>> ub.touch(fpath2)
        >>> assert all(map(exists, (dpath1, fpath1, fpath2)))
        >>> ub.delete(fpath1)
        >>> assert all(map(exists, (dpath1, fpath2)))
        >>> assert not exists(fpath1)
        >>> ub.delete(dpath1)
        >>> assert not any(map(exists, (dpath1, fpath1, fpath2)))

    Example:
        >>> import ubelt as ub
        >>> from os.path import exists, join
        >>> dpath = ub.Path.appdir('ubelt', 'delete_test2').ensuredir()
        >>> dpath1 = ub.ensuredir(join(dpath, 'dir'))
        >>> fpath1 = ub.touch(join(dpath1, 'to_remove.txt'))
        >>> assert exists(fpath1)
        >>> ub.delete(dpath)
        >>> assert not exists(fpath1)
    """
    if not os.path.exists(path):
        # if the file does exists and is not a broken link
        if os.path.islink(path):
            if verbose:  # nocover
                print('Deleting broken link="{}"'.format(path))
            os.unlink(path)
        elif os.path.isdir(path):  # nocover
            # Only on windows will a file be a directory and not exist
            if verbose:
                print('Deleting broken directory link="{}"'.format(path))
            os.rmdir(path)
        elif os.path.isfile(path):  # nocover
            # This is a windows only case
            if verbose:
                print('Deleting broken file link="{}"'.format(path))
            os.unlink(path)
        else:
            if verbose:  # nocover
                print('Not deleting non-existent path="{}"'.format(path))
    else:
        if os.path.islink(path):
            if verbose:  # nocover
                print('Deleting symbolic link="{}"'.format(path))
            os.unlink(path)
        elif os.path.isfile(path):
            if verbose:  # nocover
                print('Deleting file="{}"'.format(path))
            os.unlink(path)
        elif os.path.isdir(path):
            if verbose:  # nocover
                print('Deleting directory="{}"'.format(path))
            if sys.platform.startswith('win32') and sys.version_info[0:2] < (
                3,
                8,
            ):  # nocover
                # Workaround bug that prevents shutil from working if
                # the directory contains junctions
                # https://bugs.python.org/issue36621
                from ubelt import _win32_links

                _win32_links._win32_rmtree(path, verbose=verbose)
            else:
                import shutil

                shutil.rmtree(path)


class _atomic_write_path:
    """
    Context manager that yields a temporary path in the destination directory
    and moves it over the destination on a successful exit.

    If the block raises, the temporary file is removed and the destination is
    left untouched. This guarantees atomic replacement, but not durability in
    the event of a system crash. The `safer` library offers a related, more
    featureful alternative if a dependency is acceptable.

    Args:
        fpath (str | os.PathLike): destination file path

    Example:
        >>> from ubelt.util_io import _atomic_write_path
        >>> import ubelt as ub
        >>> dpath = ub.Path.appdir('ubelt/tests/atomic_write').ensuredir()
        >>> fpath = dpath / 'example.txt'
        >>> fpath.write_text('original')
        >>> with _atomic_write_path(fpath) as tmp_fpath:
        ...     ub.Path(tmp_fpath).write_text('updated')
        ...     assert fpath.read_text() == 'original'
        >>> assert fpath.read_text() == 'updated'

    Example:
        >>> # An exception prevents the replacement and removes the temp file
        >>> from ubelt.util_io import _atomic_write_path
        >>> import ubelt as ub
        >>> dpath = ub.Path.appdir('ubelt/tests/atomic_write').ensuredir()
        >>> fpath = dpath / 'rollback.txt'
        >>> fpath.write_text('original')
        >>> try:
        ...     with _atomic_write_path(fpath) as tmp_fpath:
        ...         ub.Path(tmp_fpath).write_text('updated')
        ...         raise RuntimeError
        ... except RuntimeError:
        ...     pass
        >>> assert fpath.read_text() == 'original'
        >>> assert not os.path.exists(tmp_fpath)
    """

    def __init__(self, fpath: str | os.PathLike) -> None:
        self.fpath = os.path.abspath(os.fspath(fpath))
        self.tmp_fpath: str | None = None

    def __enter__(self) -> str:
        dpath, fname = os.path.split(self.fpath)
        stem, ext = os.path.splitext(fname)
        fd, tmp_fpath = tempfile.mkstemp(
            dir=dpath, prefix=stem + '.tmp-', suffix=ext
        )
        os.close(fd)
        self.tmp_fpath = tmp_fpath
        return tmp_fpath

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc_type is None and self.tmp_fpath is not None:
            os.replace(self.tmp_fpath, self.fpath)
            self.tmp_fpath = None
        self._cleanup()

    def _cleanup(self) -> None:
        if self.tmp_fpath is not None:
            try:
                os.unlink(self.tmp_fpath)
            except FileNotFoundError:
                pass
            finally:
                self.tmp_fpath = None


class _atomic_write:
    """
    Context manager for writing a file atomically.

    Similar to :func:`open`, but the destination is only replaced after the
    file is written and closed successfully.

    Args:
        fpath (str | os.PathLike): destination file path
        mode (str): file mode, one of 'w', 'wt' or 'wb'
        **kwargs: extra arguments passed to :func:`open`

    Example:
        >>> from ubelt.util_io import _atomic_write
        >>> import ubelt as ub
        >>> dpath = ub.Path.appdir('ubelt/tests/atomic_write').ensuredir()
        >>> fpath = dpath / 'text.txt'
        >>> with _atomic_write(fpath, encoding='utf8') as file:
        ...     file.write('hello world')
        >>> assert fpath.read_text() == 'hello world'

    Example:
        >>> from ubelt.util_io import _atomic_write
        >>> import ubelt as ub
        >>> dpath = ub.Path.appdir('ubelt/tests/atomic_write').ensuredir()
        >>> fpath = dpath / 'binary.dat'
        >>> with _atomic_write(fpath, 'wb') as file:
        ...     file.write(b'hello world')
        >>> assert fpath.read_bytes() == b'hello world'
    """

    def __init__(
        self, fpath: str | os.PathLike, mode: str = 'w', **kwargs: typing.Any
    ) -> None:
        if mode not in {'w', 'wt', 'wb'}:
            raise ValueError('Invalid atomic write mode: {!r}'.format(mode))
        self.fpath = fpath
        self.mode = mode
        self.kwargs = kwargs
        self._stack = ExitStack()

    def __enter__(self) -> typing.IO[typing.Any]:
        with ExitStack() as stack:
            tmp_fpath = stack.enter_context(_atomic_write_path(self.fpath))
            file = stack.enter_context(
                open(tmp_fpath, self.mode, **self.kwargs)
            )
            self._stack = stack.pop_all()
        return file

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        return self._stack.__exit__(exc_type, exc_value, traceback)
