# Deterministic command logic: no network, no AI model, no browser imports.
# Pure Python so it runs in the browser via PyScript/Pyodide and on the server
# under unittest without any DOM dependency.

import re


def fresh():
    """Return a fresh demo state. Orders 104 to 107."""
    return {
        'orders': [
            {'id': 104, 'customer': 'Demo Customer A', 'amount': 450, 'paid': True, 'packed': False},
            {'id': 105, 'customer': 'Demo Customer B', 'amount': 780, 'paid': False, 'packed': False},
            {'id': 106, 'customer': 'Demo Customer C', 'amount': 220, 'paid': True, 'packed': True},
            {'id': 107, 'customer': 'Demo Customer D', 'amount': 330, 'paid': False, 'packed': True},
        ],
        'drafts': [],
        'pending': None,
    }


HELP = (
    'Say: read orders. Check payment 105 or check order 105. Unpaid orders. '
    'Mark 104 packed. Restock 5 rice. Then confirm or cancel. Say repeat or stop.'
)

# Spoken digit words, including "oh" for zero as used in "one oh four".
_DIGIT_WORDS = {
    'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4',
    'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9',
    'oh': '0',
}


def _to_digits(text):
    """Convert runs of spoken digit words to digits, e.g. 'one oh four' -> '104'."""
    result = []
    i = 0
    words = text.split()
    while i < len(words):
        if words[i] in _DIGIT_WORDS:
            digs = []
            while i < len(words) and words[i] in _DIGIT_WORDS:
                digs.append(_DIGIT_WORDS[words[i]])
                i += 1
            result.append(''.join(digs))
        else:
            result.append(words[i])
            i += 1
    return ' '.join(result)


def normalize_command(text):
    """Convert natural phrases into canonical commands.

    Returns the canonical command string, the sentinel '__STOP_LISTENING__',
    or None when the input is unclear.
    """
    t = text.lower().strip()
    t = re.sub(r'[.,!?]', '', t)
    t = _to_digits(t)
    t = re.sub(r'\s+', ' ', t).strip()

    if t in ('stop listening', 'stop voice', 'quit listening', 'stop assistant'):
        return '__STOP_LISTENING__'

    # A bare spoken number like "one oh four" -> "104".
    if t.isdigit():
        return t

    if t in ('help', 'commands', 'what can i say', 'show help'):
        return 'help'

    if t in ('repeat', 'say again', 'repeat that', 'say it again'):
        return 'repeat'

    if t in ('confirm', 'okay', 'ok', 'yes', 'apply it', 'go ahead'):
        return 'confirm'

    if t in ('cancel', 'never mind', 'forget it', 'abort', 'stop that'):
        return 'cancel'

    if t in ('read orders', 'show orders', 'list orders', 'orders',
             'what orders', 'show me orders'):
        return 'read orders'

    if t in ('unpaid orders', 'show unpaid', 'show unpaid orders',
             'which orders are unpaid', 'unpaid', 'unpaid order'):
        return 'unpaid orders'

    # "is order 105 paid" / "check order 105" / "payment of order 105"
    m = re.match(r'^(?:is|check|payment of|payment for)\s*order\s*(\d+)\s*(paid)?$', t)
    if m:
        return 'check order ' + m.group(1)
    m = re.match(r'^(?:check payment|check order)\s+(\d+)$', t)
    if m:
        return 'check order ' + m.group(1)

    # "mark 104 packed" / "pack order 104" / "mark order 104 packed"
    m = re.match(r'^(?:mark|pack|set)(?: order)?\s+(\d+)\s*(packed)?$', t)
    if m:
        return 'mark ' + m.group(1) + ' packed'

    # "restock 5 rice"
    m = re.match(r'^(?:restock|order|save draft)\s+(\d+)\s+(.+)$', t)
    if m:
        return 'restock ' + m.group(1) + ' ' + m.group(2)

    return None


def describe(o, priv=False):
    """Describe one order. Names and amounts are left out unless priv is True."""
    base = "Order {id}: {paid}, {packed}.".format(
        id=o['id'],
        paid='paid' if o['paid'] else 'not paid',
        packed='packed' if o['packed'] else 'not packed',
    )
    if priv:
        return "Order {id}: {customer}, {amount} rupees, {paid}, {packed}.".format(
            id=o['id'],
            customer=o['customer'],
            amount=o['amount'],
            paid='paid' if o['paid'] else 'not paid',
            packed='packed' if o['packed'] else 'not packed',
        )
    return base


STOP_LISTENING = '__STOP_LISTENING__'


def run(state, input_str, priv=False):
    """Run one command against state. Returns {'state': ..., 'say': ...}.

    If the input is the stop-listening sentinel, the say value is
    STOP_LISTENING and state is unchanged.
    """
    t = str(input_str).lower()
    t = re.sub(r'[.,!?]', '', t).strip()

    def out(say, s=None):
        if s is None:
            s = state
        return {'state': s, 'say': say}

    # Natural-language phrase normalization.
    canonical = normalize_command(t)
    if canonical == STOP_LISTENING:
        return {'state': state, 'say': STOP_LISTENING}
    if canonical is None:
        return out('I did not understand. Say help to hear the commands.')
    t = canonical

    if t == 'confirm':
        p = state.get('pending')
        if not p:
            return out('There is nothing to confirm.')
        next_state = dict(state)
        next_state['pending'] = None
        if p['type'] == 'pack':
            next_state['orders'] = [
                {**o, 'packed': True} if o['id'] == p['id'] else o
                for o in state['orders']
            ]
        else:
            next_state['drafts'] = list(state['drafts']) + [{'item': p['item'], 'qty': p['qty']}]
        return out('Confirmed. Demo data updated.', next_state)

    if t == 'cancel':
        if state.get('pending'):
            return out('Cancelled. Nothing changed.', {**state, 'pending': None})
        return out('There is nothing to cancel.', {**state, 'pending': None})

    # Any other command drops a pending change, so a later "confirm" cannot
    # apply a stale one.
    clean = {**state, 'pending': None}
    note = 'Earlier change cancelled. ' if state.get('pending') else ''

    def reply(say, s=None):
        if s is None:
            s = clean
        return out(note + say, s)

    if t == 'help':
        return reply(HELP)

    if t == 'read orders':
        return reply(' '.join(describe(o, priv) for o in state['orders']))

    if t == 'unpaid orders':
        u = [o for o in state['orders'] if not o['paid']]
        if u:
            return reply(' '.join(describe(o, priv) for o in u))
        return reply('No unpaid orders.')

    m = re.match(r'^(?:check payment|check order|mark)(?: order)? (\d+)( packed)?$', t)
    if m:
        oid = int(m.group(1))
        o = next((x for x in state['orders'] if x['id'] == oid), None)
        if not o:
            return reply('Order {oid} was not found. Say read orders to hear the numbers.'.format(oid=oid))
        if t.startswith('check'):
            return reply(describe(o, priv))
        if not m.group(2):
            return reply('To pack it, say: mark {oid} packed.'.format(oid=oid))
        if o['packed']:
            return reply('Order {oid} is already packed.'.format(oid=oid))
        warning = '' if o['paid'] else 'Warning: it is not paid. '
        return reply(
            'Preview: mark order {oid} as packed. {warning}Say confirm or cancel.'.format(oid=oid, warning=warning),
            {**clean, 'pending': {'type': 'pack', 'id': oid}},
        )

    m = re.match(r'^restock (\d+) (.+)$', t)
    if m:
        qty = int(m.group(1))
        item = m.group(2).strip()
        if qty < 1 or qty > 999 or not item:
            return reply('Enter an item and a quantity from 1 to 999.')
        return reply(
            'Preview: save a restock draft for {qty} {item}. Nothing is sent. Say confirm or cancel.'.format(
                qty=qty, item=item
            ),
            {**clean, 'pending': {'type': 'draft', 'item': item, 'qty': qty}},
        )

    return reply('I did not understand. Say help to hear the commands.')
