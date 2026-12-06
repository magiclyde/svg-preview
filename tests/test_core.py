"""End-to-end smoke test for core.py using the real rsvg-convert.

Run:  python3 -I tests/test_core.py
"""

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SVG = open(os.path.join(HERE, 'sample.svg'), 'rb').read()


def main():
    tmp = tempfile.mkdtemp(prefix='svg-preview-test-')

    # 1. basic conversion produces a non-empty PNG
    p1 = core.convert(SVG, 'rsvg-convert', cache_dir=tmp)
    assert os.path.isfile(p1) and os.path.getsize(p1) > 0, 'PNG 未生成'
    mtime = os.path.getmtime(p1)

    # 2. identical content hits the cache (same path, file untouched)
    time.sleep(0.05)
    p2 = core.convert(SVG, 'rsvg-convert', cache_dir=tmp)
    assert p2 == p1, '缓存未命中'
    assert os.path.getmtime(p1) == mtime, '缓存文件被重写'

    # 3. different content / zoom -> different cache entries
    other = b'<svg xmlns="http://www.w3.org/2000/svg">'
    other += b'<rect width="10" height="10" fill="red"/></svg>'
    p3 = core.convert(other, 'rsvg-convert', cache_dir=tmp)
    p4 = core.convert(SVG, 'rsvg-convert', zoom=2.0, cache_dir=tmp)
    assert p3 not in (p1, p4) and p4 != p1, '缓存 key 有冲突'

    # 4. broken SVG -> ConversionError
    try:
        core.convert(b'<not-svg/>', 'rsvg-convert', cache_dir=tmp)
    except core.ConversionError:
        pass
    else:
        raise AssertionError('非法 SVG 应抛出 ConversionError')

    # 5. missing converter -> ConverterNotFoundError
    try:
        core.convert(SVG, 'definitely-not-a-converter', cache_dir=tmp)
    except core.ConverterNotFoundError:
        pass
    else:
        raise AssertionError('缺失转换器应抛出 ConverterNotFoundError')

    print('ALL TESTS PASSED')


if __name__ == '__main__':
    main()
