import csv
import threading
import time
from functools import wraps


class CellAdvancedError(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def _number(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _field(parts, index):
    return parts[index] if index < len(parts) else None


def _rat(value):
    value = (value or '').upper()
    if value == 'LTE':
        return 'LTE'
    if value.startswith('NR5G'):
        return 'NR'
    return None


def _band(rat, arfcn, supplied=None):
    number = _number(supplied)
    if number is not None:
        return ('N' if rat == 'NR' else 'B') + str(number)
    if arfcn is None:
        return None
    if rat == 'LTE':
        ranges = (
            (0, 599, 1), (600, 1199, 2), (1200, 1949, 3), (1950, 2399, 4),
            (2400, 2649, 5), (2650, 2749, 6), (2750, 3449, 7),
            (3450, 3799, 8), (3800, 4149, 9), (4150, 4749, 10),
            (4750, 4949, 11), (4950, 5179, 12), (5180, 5279, 13),
            (5280, 5379, 14), (5730, 5849, 17), (5850, 5999, 18),
            (6000, 6149, 19), (6150, 6449, 20), (6450, 6599, 21),
            (6600, 7399, 22), (7500, 7699, 23), (7700, 8039, 24),
            (8040, 8689, 25), (8690, 9039, 26), (9040, 9209, 27),
            (9210, 9659, 28), (9660, 9769, 29), (9770, 9869, 30),
            (9870, 9919, 31), (9920, 10359, 32), (10360, 10859, 33),
            (10860, 11059, 34), (11060, 11259, 35), (11260, 11459, 36),
            (11460, 11659, 37), (37750, 38249, 38), (38250, 38649, 39),
            (38650, 39649, 40), (39650, 41589, 41), (41590, 43589, 42),
            (43590, 45589, 43), (45590, 46589, 44), (46790, 54539, 46),
            (54540, 55239, 48), (65536, 68607, 65), (68607, 70335, 66),
        )
    else:
        ranges = (
            (151600, 160600, 28), (185000, 192000, 8),
            (361000, 376000, 3), (422000, 434000, 1),
            (460000, 480000, 40), (499200, 537999, 41),
            (620000, 653333, 78), (620000, 680000, 77),
            (693334, 733333, 79),
        )
    for low, high, band in ranges:
        if low <= arfcn <= high:
            return ('N' if rat == 'NR' else 'B') + str(band)
    return None


def _nr_scs_khz(value):
    try:
        return {0: 15, 1: 30, 2: 60, 3: 120, 4: 240}.get(int(value), 30)
    except (TypeError, ValueError):
        return 30


def parse_qeng(text, is_serving, allow_empty=False):
    if not text or 'ERROR' in text.upper():
        raise CellAdvancedError('modem returned an error or empty response')
    rows = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line.startswith('+QENG:'):
            continue
        try:
            parts = next(csv.reader([line], skipinitialspace=True))
        except (csv.Error, StopIteration):
            continue
        if is_serving:
            rat = _rat(_field(parts, 2))
            arfcn = _number(_field(parts, 9))
            pci = _number(_field(parts, 7))
            supplied_band = _field(parts, 10)
            rsrp = _number(_field(parts, 12))
            rsrq = _number(_field(parts, 13))
            sinr = _number(_field(parts, 14))
        else:
            rat = _rat(_field(parts, 1))
            arfcn = _number(_field(parts, 2))
            pci = _number(_field(parts, 3))
            supplied_band = None
            rsrp = _number(_field(parts, 4))
            rsrq = _number(_field(parts, 5))
            sinr = _number(_field(parts, 6))
        if rat is None or arfcn is None or pci is None:
            continue
        rows.append({
            'rat': rat,
            'band': _band(rat, arfcn, supplied_band),
            'arfcn': arfcn,
            'pci': pci,
            'rsrp': rsrp,
            'rsrq': rsrq,
            'sinr': sinr,
            'scs': _number(_field(parts, 15)) if rat == 'NR' else None,
            'is_serving': bool(is_serving),
        })
    if not rows and not allow_empty:
        raise CellAdvancedError('no valid cell records in modem response')
    return rows


def parse_qscan(text):
    if not text or 'ERROR' in text.upper():
        raise CellAdvancedError('modem returned an error or empty response')
    rows = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line.startswith('+QSCAN:'):
            continue
        try:
            parts = next(csv.reader([line], skipinitialspace=True))
        except (csv.Error, StopIteration):
            continue
        rat = _rat(parts[0].split(':', 1)[-1].strip().strip('"'))
        arfcn = _number(_field(parts, 3))
        pci = _number(_field(parts, 4))
        if rat is None or arfcn is None or pci is None:
            continue
        rows.append({
            'rat': rat,
            'band': _band(rat, arfcn),
            'arfcn': arfcn,
            'pci': pci,
            'rsrp': _number(_field(parts, 5)),
            'rsrq': _number(_field(parts, 6)),
            'sinr': _number(_field(parts, 7)),
            'scs': _number(_field(parts, 8)) if rat == 'NR' else None,
            'is_serving': False,
        })
    if not rows:
        raise CellAdvancedError('no valid cell records in modem response')
    return rows


def validate_lock(rat, arfcn, pci):
    rat = str(rat).strip().upper()
    if rat not in ('LTE', 'NR') or isinstance(arfcn, bool) or isinstance(pci, bool):
        raise CellAdvancedError('invalid lock parameters', 400)
    try:
        arfcn, pci = int(arfcn), int(pci)
    except (TypeError, ValueError):
        raise CellAdvancedError('invalid lock parameters', 400)
    arfcn_max = 65535 if rat == 'LTE' else 3279165
    if not 0 <= arfcn <= arfcn_max or not 0 <= pci <= 1007:
        raise CellAdvancedError('lock parameters out of range', 400)
    return rat, arfcn, pci


_active_scan_lock = threading.Lock()


def _serial_transaction(function):
    @wraps(function)
    def run(client, *args, **kwargs):
        active = function.__name__ == 'scan' and kwargs.get('active', False)
        if active and not _active_scan_lock.acquire(blocking=False):
            raise CellAdvancedError('cell scan already in progress', 409)
        try:
            with client.serial_lock:
                return function(client, *args, **kwargs)
        finally:
            if active:
                _active_scan_lock.release()
    return run


def _at(client, command, timeout=8.0):
    response = client.at_command(command, timeout=timeout)
    if response is None:
        raise CellAdvancedError('modem serial timeout or busy')
    if 'ERROR' in response.upper():
        raise CellAdvancedError('modem rejected command: ' + response.strip())
    return response


def _parse_lock(text, rat):
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line.startswith('+QNWLOCK:'):
            continue
        try:
            parts = next(csv.reader([line], skipinitialspace=True))
        except (csv.Error, StopIteration):
            continue
        state = _number(_field(parts, 1))
        if state == 0:
            return None
        if rat == 'NR' and state not in (0, 1):
            pci = _number(_field(parts, 1))
            arfcn = _number(_field(parts, 2))
            scs = _number(_field(parts, 3))
            band = _number(_field(parts, 4))
            if arfcn is not None and pci is not None:
                return {'rat': rat, 'arfcn': arfcn, 'pci': pci, 'scs': scs, 'band': band}
        if state == 1:
            arfcn = _number(_field(parts, 2))
            pci = _number(_field(parts, 3))
            if arfcn is not None and pci is not None:
                return {'rat': rat, 'arfcn': arfcn, 'pci': pci}
    raise CellAdvancedError('no valid lock status in modem response')


def _query_lock(client, rat):
    family = 'common/4g' if rat == 'LTE' else 'common/5g'
    response = _at(client, f'AT+QNWLOCK="{family}"')
    return _parse_lock(response, rat)


def _wait_lock_state(client, rat, expected):
    deadline = time.monotonic() + 2.0
    last_error = None
    while True:
        try:
            current = _query_lock(client, rat)
            if expected is None and current is None:
                return None
            if expected is not None and current and \
                    current['arfcn'] == expected['arfcn'] and current['pci'] == expected['pci']:
                return current
        except CellAdvancedError as error:
            last_error = error
        if time.monotonic() >= deadline:
            break
        time.sleep(0.2)
    if last_error:
        raise CellAdvancedError('lock command was not applied: ' + str(last_error))
    raise CellAdvancedError('lock command was not applied')


@_serial_transaction
def scan(client, active=False):
    serving_text = _at(client, 'AT+QENG="servingcell"')
    neighbour_text = _at(client, 'AT+QENG="neighbourcell"')
    serving = parse_qeng(serving_text, True)
    neighbours = parse_qeng(neighbour_text, False, allow_empty=True)
    neighbours.sort(key=lambda row: row['rsrp'] if row['rsrp'] is not None else -9999,
                    reverse=True)
    locks = {}
    lock_errors = {}
    for rat in ('LTE', 'NR'):
        try:
            locks[rat] = _query_lock(client, rat)
        except CellAdvancedError as error:
            locks[rat] = None
            lock_errors[rat] = str(error)
    if active:
        identities = {(row['rat'], row['arfcn'], row['pci'])
                      for row in serving + neighbours}
        for row in parse_qscan(_at(client, 'AT+QSCAN=3,1', timeout=90.0)):
            identity = (row['rat'], row['arfcn'], row['pci'])
            if identity not in identities:
                neighbours.append(row)
                identities.add(identity)
        neighbours.sort(key=lambda row: row['rsrp'] if row['rsrp'] is not None else -9999,
                        reverse=True)
    return {
        'cells': serving + neighbours,
        'locks': locks,
        'lock_errors': lock_errors,
        'supported_rats': ['LTE', 'NR'],
        'verified': False,
    }


@_serial_transaction
def lock(client, rat, arfcn, pci):
    rat, arfcn, pci = validate_lock(rat, arfcn, pci)
    family = 'common/4g' if rat == 'LTE' else 'common/5g'
    state = scan(client)
    if rat == 'NR':
        target = next((row for row in state['cells']
                       if row['rat'] == 'NR' and row['arfcn'] == arfcn and row['pci'] == pci), None)
        band = target.get('band') if target else _band(rat, arfcn)
        if not band:
            raise CellAdvancedError('NR band is required for cell lock', 400)
        scs = _nr_scs_khz(target.get('scs')) if target else 30
        _at(client, f'AT+QNWLOCK="{family}",{pci},{arfcn},{scs},{band[1:]}')
    else:
        _at(client, f'AT+QNWLOCK="{family}",1,{arfcn},{pci}')
    current = _wait_lock_state(client, rat, {'arfcn': arfcn, 'pci': pci})
    state['locks'][rat] = current
    state['lock_errors'].pop(rat, None)
    state['verified'] = True
    return state


@_serial_transaction
def unlock(client, rat):
    rat, _arfcn, _pci = validate_lock(rat, 0, 0)
    family = 'common/4g' if rat == 'LTE' else 'common/5g'
    try:
        state = scan(client)
    except CellAdvancedError:
        state = {
            'cells': [],
            'locks': {'LTE': None, 'NR': None},
            'lock_errors': {},
            'supported_rats': ['LTE', 'NR'],
            'verified': False,
        }
    _at(client, f'AT+QNWLOCK="{family}",0')
    _wait_lock_state(client, rat, None)
    state['locks'][rat] = None
    state['lock_errors'].pop(rat, None)
    state['verified'] = True
    return state
