"""Check science fringe and atmospheric phase plots and selections on disposable tables.

Usage: python3 test_multiband_copy.py CALIBRATION_TABLES CASA_PYTHON
"""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np

from multiband import MultiBand

READER = Path(__file__).with_name('fringe_reader.py').resolve()


def check(source, casa, scratch):
    dest = scratch / source.name
    shutil.copytree(source, dest)
    output = scratch / (source.name + '.py')
    args = SimpleNamespace(vis=dest, casa_python=casa, output=output, overwrite=False)
    review = MultiBand(args)
    cache = scratch / 'compare.npz'

    def snapshot(path):
        options = ['--time-series', '--atmo'] if source.name == 'atmo_sc.t' else ['--time-series']
        subprocess.run([casa, str(READER), str(path), str(cache), *options],
                       cwd=scratch, capture_output=True, check=True)
        with np.load(cache) as data:
            return dict(data)

    raw = snapshot(source)
    flags = raw['FLAG']
    for ant in review.api('state', {})['ants']:
        points = review.api('points', {'ant': ant})['points']
        ids = np.flatnonzero(raw['ANTENNA'][raw['ANTENNA1']] == ant)
        assert [p[0] for p in points] == ids.tolist()
        for row, time, field, scan, approved, *values in points:
            assert not approved
            assert time == raw['TIME'][row] - 40587 * 86400
            assert (field, scan) == (raw['FIELD_ID'][row], raw['SCAN_NUMBER'][row])
            if source.name == 'atmo_sc.t':
                gain = raw['CPARAM'][0, 0, row]
                assert len(values) == 1  # The L and R panels share this gain.
                if flags[0, 0, row] or not np.isfinite(gain) or gain == 0:
                    assert values[0] is None
                else:
                    expected = np.rad2deg(np.arctan2(gain.imag, gain.real))
                    np.testing.assert_allclose((values[0] - expected + 180) % 360 - 180,
                                               0, atol=1e-9)
                continue
            for j, hand in enumerate((4, 0)):
                phase, delay, rate = raw['FPARAM'][hand:hand+3, 0, row]
                expected = [raw['SNR'][hand, 0, row], rate * 1e12, delay,
                            (np.rad2deg(phase) + 180) % 360 - 180]
                for i, slot in enumerate((hand, hand+2, hand+1, hand)):
                    value = values[j*4+i]
                    if flags[slot, 0, row] or not np.isfinite(expected[i]):
                        assert value is None
                    else:
                        assert np.isclose(value, expected[i])

    # A reference-antenna point and an interval on a different antenna.
    expected_flags = flags.copy()
    for index, ant in enumerate(('AA', 'AX')):
        usable = (raw['ANTENNA'][raw['ANTENNA1']] == ant) & ~flags[0, 0]
        if index == 0:
            ids = np.flatnonzero(usable & (raw['ANTENNA1'] == raw['ANTENNA2']))[:1]
        else:
            ids = np.flatnonzero(usable)
            ids = ids[np.argsort(raw['TIME'][ids])][:4]
        assert len(ids) == (1 if index == 0 else 4)
        draft = review.api('pick', dict(ant=ant, ids=ids.tolist()))
        query = dict(ant=ant, index=index, **draft)
        assert review.api('preview', query)['ids'] == sorted(ids.tolist())
        review.api('approve', query)
        expected_flags[:, :, ids] = True

    # Only execute literal calls whose target is the table inside this tempdir.
    runner = """
import ast, pathlib, sys
from casatasks import flagdata
dest, output = map(pathlib.Path, sys.argv[1:])
assert dest.parent == pathlib.Path.cwd()
for line in output.read_text().splitlines():
    call = ast.parse(line, mode='eval').body
    assert isinstance(call, ast.Call) and call.func.id == 'flagdata' and not call.args
    args = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
    assert args['vis'] == str(dest)
    flagdata(**args)
"""
    subprocess.run([casa, '-c', runner, str(dest), str(output)], cwd=scratch,
                   capture_output=True, check=True)
    np.testing.assert_array_equal(snapshot(dest)['FLAG'], expected_flags)
    np.testing.assert_array_equal(snapshot(source)['FLAG'], flags)
    print(source.name, 'verified plot values and complete FLAG cube', flush=True)


if __name__ == '__main__':
    directory = Path(sys.argv[1]).resolve()
    with TemporaryDirectory() as tmp:
        for name in ('ff_mb_sci_l.t', 'ff_mb_sci_s.t'):
            check(directory/name, sys.argv[2], Path(tmp).resolve())
        if (directory/'atmo_sc.t').is_dir():
            check(directory/'atmo_sc.t', sys.argv[2], Path(tmp).resolve())
