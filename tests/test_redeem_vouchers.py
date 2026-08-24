from app import allocate_redeem_voucher


class FakeCursor:
    def __init__(self, rows):
        self._rows = list(rows)
        self.executed_queries = []

    def execute(self, query, params=None):
        self.executed_queries.append((query, params))

    def fetchone(self):
        if self._rows:
            return self._rows.pop(0)
        return None

    def close(self):
        return None


class FakeConnection:
    def __init__(self):
        self.committed = False
        self.rolled_back = False
        self.in_transaction = False
        self.started_transactions = 0

    def start_transaction(self):
        self.started_transactions += 1
        return None

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


def test_allocate_redeem_voucher_assigns_available_code_and_deducts_coins():
    cursor = FakeCursor([
        {'id': 7, 'coins': 500.0},
        {'id': 11, 'code': 'GP30OFF01', 'label': 'Google Play ₹30', 'coins_cost': 300},
    ])
    connection = FakeConnection()

    code, new_balance, error_message = allocate_redeem_voucher(
        connection,
        cursor,
        7,
        'Google Play ₹30',
        300,
    )

    assert code == 'GP30OFF01'
    assert new_balance == 200.0
    assert error_message is None
    assert connection.committed is True


def test_allocate_redeem_voucher_reuses_existing_transaction():
    cursor = FakeCursor([
        {'id': 7, 'coins': 500.0},
        {'id': 11, 'code': 'GP30OFF01', 'label': 'Google Play 30', 'coins_cost': 300},
    ])
    connection = FakeConnection()
    connection.in_transaction = True

    code, new_balance, error_message = allocate_redeem_voucher(
        connection,
        cursor,
        7,
        'Google Play 30',
        300,
    )

    assert code == 'GP30OFF01'
    assert new_balance == 200.0
    assert error_message is None
    assert connection.started_transactions == 0
