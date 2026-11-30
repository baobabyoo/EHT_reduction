"""Time-domain review of science fringe fits and atmospheric phase solutions."""
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from bandpass import CommandJournal
from calibration_import import ImportedReview, read_calls
from selections import command, utc


def unix_time(text):
    return datetime.strptime(text, '%Y/%m/%d/%H:%M:%S.%f').replace(tzinfo=timezone.utc).timestamp()


class MultiBand:
    def __init__(self, args):
        self.path = Path(args.vis).resolve()
        out = Path(args.output)
        if Path.cwd() == Path(__file__).resolve().parent and not out.is_absolute():
            out = self.path.parent.parent / out
        out = out.resolve()
        if out == self.path or self.path in out.parents:
            raise ValueError('Choose an output outside the calibration table')
        with TemporaryDirectory() as tmp:
            cache = Path(tmp) / 'solutions.npz'
            self.atmospheric = self.path.name == 'atmo_sc.t'
            reader = [args.casa_python, str(Path(__file__).with_name('fringe_reader.py')),
                      str(self.path), str(cache), '--time-series']
            if self.atmospheric:
                reader.append('--atmo')
            run = subprocess.run(reader, cwd=tmp,
                                 capture_output=True, text=True)
            if run.returncode:
                raise ValueError('CASA table read failed: ' + (run.stderr + run.stdout)[-2000:])
            with np.load(cache) as data:
                d = dict(data)
        self.ant = d['ANTENNA'][d['ANTENNA1']]
        self.auto = d['ANTENNA1'] == d['ANTENNA2']
        self.ref = np.where(d['ANTENNA2'] >= 0, d['ANTENNA'][d['ANTENNA2']], '')
        self.time = d['TIME'] - 40587 * 86400
        self.field = d['FIELD_ID']
        self.names = list(map(str, d['FIELD']))
        self.scan = d['SCAN_NUMBER']
        self.spw = d['SPECTRAL_WINDOW_ID']
        flags = d['FLAG'][:, 0]
        self.available = ~flags.all(axis=0)
        if self.atmospheric:
            gain = d['CPARAM'][0, 0]
            valid = self.available & np.isfinite(gain) & (gain != 0)
            phase = (np.angle(gain, deg=True) + 180) % 360 - 180
            self.values = np.where(valid, phase, np.nan)[:, None]
        else:
            columns = []
            for base in (4, 0):  # L on the left, R on the right.
                for slot, values in [(base, d['SNR'][base, 0]),
                                     (base+2, d['FPARAM'][base+2, 0] * 1e12),
                                     (base+1, d['FPARAM'][base+1, 0]),
                                     (base, (np.degrees(d['FPARAM'][base, 0]) + 180) % 360 - 180)]:
                    columns.append(np.where(flags[slot] | ~np.isfinite(values), np.nan, values))
            self.values = np.stack(columns, axis=1)
        self.imported = ImportedReview(args, [self.path], out, self.parse)
        digest = hashlib.sha256()
        for key in sorted(d):
            digest.update(d[key].tobytes())
        self.log = CommandJournal(out, dict(table=str(self.path), snapshot=digest.hexdigest(),
                                            **self.imported.identity), args.overwrite)

    def mask(self, k):
        required = {'vis', 'mode', 'scan', 'field', 'spw', 'antenna', 'timerange', 'flagbackup'}
        if (set(k) != required or k['vis'] != str(self.path) or k['mode'] != 'manual'
                or k['flagbackup'] is not True):
            raise ValueError('Expected a manual whole-solution command for the loaded table')
        ant = k['antenna'].removesuffix('&&&')
        auto = ant != k['antenna']
        lo, hi = map(unix_time, k['timerange'].split('~'))
        # Account for decimal UTC serialization at the boundary.
        scope = ((self.scan == int(k['scan'])) & (self.field == int(k['field']))
                 & (self.spw == int(k['spw'])) & (self.time >= lo) & (self.time <= hi))
        rows = scope & (self.ant == ant) & (self.auto == auto)
        if not auto and np.any(scope & (self.ref == ant)):
            raise ValueError('Reference antenna changes in this interval; narrow the selection')
        if not rows.any():
            raise ValueError('Selection contains no solutions')
        return rows

    def parse(self, text):
        calls = [k for k, _ in read_calls(text, False)]
        for k in calls:
            self.mask(k)
        return calls

    def proposals(self, ant, ids):
        ids = sorted(set(ids))
        if (not ids or any(type(i) is not int or i < 0 or i >= len(self.ant) for i in ids)
                or np.any(self.ant[ids] != ant)):
            raise ValueError('Pick solutions on the current antenna')
        selected = np.zeros(len(self.ant), dtype=bool)
        selected[ids] = True
        groups = {(self.field[i], self.scan[i], self.spw[i], self.auto[i]) for i in ids}
        calls = []
        for field, scan, spw, auto in sorted(groups):
            group = ((self.ant == ant) & (self.field == field) & (self.scan == scan)
                     & (self.spw == spw) & (self.auto == auto))
            rows = np.flatnonzero(group)
            rows = rows[np.argsort(self.time[rows])]
            hit = np.flatnonzero(selected[rows])
            for run in np.split(hit, np.flatnonzero(np.diff(hit) != 1) + 1):
                subset = rows[run]
                # CASA time selection needs a finite margin around fractional seconds.
                lo, hi = self.time[subset[[0, -1]]] + [-.02, .02]
                k = dict(vis=str(self.path), mode='manual', antenna=ant + ('&&&' if auto else ''),
                         field=str(field), scan=str(scan), spw=str(spw),
                         timerange=utc(lo) + '~' + utc(hi), flagbackup=True)
                if not np.array_equal(np.flatnonzero(self.mask(k)), np.sort(subset)):
                    raise ValueError('These solution times cannot be isolated by the CASA selector')
                calls.append(k)
        return calls

    def api(self, action, q):
        if action == 'state':
            return dict(ants=sorted(set(self.ant)), fields=self.names, out=str(self.log.out),
                        table=self.path.name, atmospheric=self.atmospheric)
        ant = q['ant']
        if action == 'points':
            ids = np.flatnonzero(self.ant == ant)
            approved = {i for step in self.log.data['steps'] for i in step.get('rows', [])}
            return dict(points=[[int(i), float(self.time[i]), int(self.field[i]), int(self.scan[i]),
                                 i in approved, *[float(v) if np.isfinite(v) else None
                                                  for v in self.values[i]]] for i in ids])
        if action == 'pick':
            return dict(text='\n'.join(command(k) for k in self.proposals(ant, q['ids'])))
        if action in ('preview', 'approve'):
            calls = self.parse(q['text'])
            rows = set()
            for k in calls:
                if k['antenna'].removesuffix('&&&') != ant:
                    raise ValueError('Preview one antenna at a time')
                rows.update(map(int, np.flatnonzero(self.mask(k) & self.available)))
            if action == 'approve':
                if not rows or q['index'] != len(self.log.data['steps']):
                    raise ValueError('Empty or stale selection; refresh the preview')
                self.log.add(dict(calls=calls, rows=sorted(rows), reason=q.get('reason', '')))
            return dict(ids=sorted(rows))
        raise ValueError('Unknown time-series action')
