"""Read an rPICARD CASA fringe or atmospheric calibration table with CASA Python."""
import sys
from pathlib import Path
from contextlib import contextmanager
import numpy as np
from casatools import table

root = Path(sys.argv[1])

@contextmanager
def opened(name):
    tb = table()
    tb.open(str(root / name), nomodify=True, lockoptions={'option': 'usernoread'})
    try:
        yield tb
    finally:
        tb.close()

with opened('') as tb:
    atmospheric = '--atmo' in sys.argv[3:]
    expected_type = 'T Jones' if atmospheric else 'Fringe Jones'
    if tb.getkeyword('VisCal') != expected_type:
        raise ValueError(f'Expected a {expected_type} calibration table')
    parameter = 'CPARAM' if atmospheric else 'FPARAM'
    columns = ['ANTENNA1', 'SCAN_NUMBER', 'FIELD_ID', 'SPECTRAL_WINDOW_ID', parameter, 'FLAG']
    if '--time-series' in sys.argv[3:]:
        columns.extend(['TIME', 'ANTENNA2'])
        if not atmospheric:
            columns.append('SNR')
    data = {k: tb.getcol(k) for k in columns}
    expected_shape = (1 if atmospheric else 8, 1, tb.nrows())
    for column in (parameter, 'FLAG', 'SNR'):
        if column in data and data[column].shape != expected_shape:
            raise ValueError(f'Expected {column} with shape {expected_shape} for {expected_type}')
for name in ('ANTENNA', 'FIELD'):
    with opened(name) as tb:
        data[name] = np.asarray(tb.getcol('NAME'), dtype=str)
with opened('SPECTRAL_WINDOW') as tb:
    data['GHz'] = np.array([tb.getcell('CHAN_FREQ', i).mean()/1e9 for i in range(tb.nrows())])
np.savez(sys.argv[2], **data)
