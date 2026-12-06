"""SVG -> PNG conversion with content-hash caching.

This module must NOT import `sublime`, so it stays testable outside
Sublime Text. All Sublime integration lives in svg_preview.py.
"""

import hashlib
import os
import shutil
import subprocess
import tempfile

MAX_CACHE_FILES = 50


class ConverterNotFoundError(Exception):
    """Converter binary is missing or unsupported."""


class ConversionError(Exception):
    """Converter ran but failed."""


def find_converter(name):
    """Return a usable converter path, or None."""
    if os.path.sep in name or (os.path.altsep and os.path.altsep in name):
        return name if os.path.isfile(name) else None
    return shutil.which(name)


def _cmd(converter, src, dst, zoom):
    if converter.endswith('rsvg-convert'):
        return [converter, '--zoom', '{}'.format(zoom), '-o', dst, src]
    if converter.endswith('inkscape'):
        return [converter, '--export-type=png',
                '--export-dpi', '{}'.format(96 * zoom), '-o', dst, src]
    if converter.endswith('magick'):
        return [converter, '-background', 'none',
                '-density', '{}'.format(96 * zoom), src, dst]
    raise ConverterNotFoundError(
        "未知转换器 '{}'（支持 rsvg-convert / inkscape / magick）".format(converter))


def _prune(cache_dir, keep):
    files = [os.path.join(cache_dir, f) for f in os.listdir(cache_dir)]
    files.sort(key=os.path.getmtime)
    for f in files[:-keep]:
        try:
            os.remove(f)
        except OSError:
            pass


def convert(content, converter='rsvg-convert', zoom=1.0, cache_dir=None):
    """Convert SVG bytes to PNG, cached by content+converter+zoom.

    Returns the path of the cached PNG file.
    """
    if not content or not converter:
        raise ConverterNotFoundError('converter 未设置')
    if cache_dir is None:
        cache_dir = os.path.join(tempfile.gettempdir(), 'sublime-svg-preview')
    os.makedirs(cache_dir, exist_ok=True)

    key = hashlib.sha1()
    key.update(content)
    key.update(converter.encode('utf-8'))
    key.update('{:.3f}'.format(zoom).encode('utf-8'))
    digest = key.hexdigest()

    png = os.path.join(cache_dir, digest + '.png')
    if os.path.isfile(png) and os.path.getsize(png) > 0:
        return png

    if not find_converter(converter):
        raise ConverterNotFoundError(
            "未找到转换器 '{}'。请安装 librsvg（sudo apt install librsvg2-bin），"
            "或在 svg_preview.sublime-settings 中把 converter 改为 "
            "inkscape / magick 的路径。".format(converter))

    src = os.path.join(cache_dir, digest + '.svg')
    with open(src, 'wb') as f:
        f.write(content)
    try:
        proc = subprocess.run(_cmd(converter, src, png, zoom),
                              capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        raise ConversionError('转换超时（60s）')
    finally:
        try:
            os.remove(src)
        except OSError:
            pass

    if proc.returncode != 0:
        try:
            os.remove(png)
        except OSError:
            pass
        err = proc.stderr.decode('utf-8', 'replace').strip()
        raise ConversionError(err[:500] or '转换器退出码 {}'.format(proc.returncode))
    if not os.path.isfile(png) or os.path.getsize(png) == 0:
        raise ConversionError('转换器没有产出 PNG 文件')

    _prune(cache_dir, MAX_CACHE_FILES)
    return png
