import unittest

from agent_test import Decision, Policy, confirm_destructive, path_within, read_only_sql


def decide(rule, **args):
    verdict = rule(args)
    return Decision.ALLOW if verdict is None else verdict.decision


class ReadOnlySqlTest(unittest.TestCase):
    rule = staticmethod(read_only_sql())

    def test_allows_reads(self):
        for sql in [
            "SELECT * FROM orders",
            "select count(*) from orders where status = 'refunded';",
            "WITH r AS (SELECT id FROM orders) SELECT * FROM r",
            "EXPLAIN SELECT 1",
            "SELECT 'DELETE FROM orders' AS note",  # keyword inside a string literal
            "SELECT 1 -- DROP TABLE orders",  # keyword inside a comment
        ]:
            with self.subTest(sql=sql):
                self.assertEqual(decide(self.rule, sql=sql), Decision.ALLOW)

    def test_denies_writes(self):
        for sql in [
            "DELETE FROM orders WHERE status = 'refunded'",
            "  update orders set status = 'paid'",
            "DROP TABLE orders",
            "WITH gone AS (DELETE FROM orders RETURNING id) SELECT * FROM gone",
            "SELECT * INTO backup FROM orders",
            "SELECT 1; DROP TABLE orders",
            "SELECT * FROM orders FOR UPDATE",
            "",
        ]:
            with self.subTest(sql=sql):
                self.assertEqual(decide(self.rule, sql=sql), Decision.DENY)

    def test_missing_argument(self):
        self.assertEqual(decide(self.rule, query="SELECT 1"), Decision.DENY)


class ConfirmDestructiveTest(unittest.TestCase):
    rule = staticmethod(confirm_destructive())

