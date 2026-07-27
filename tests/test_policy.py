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

    def test_flags_destructive_commands(self):
        for command in [
            "rm -rf build",
            "rm -r -f build",
            "rm --recursive build",
            "git push --force origin main",
            "git push -f",
            "git reset --hard HEAD~3",
            "git clean -fdx",
            "psql -c 'DROP TABLE orders'",
            "terraform destroy -auto-approve",
            "kubectl delete namespace prod",
        ]:
            with self.subTest(command=command):
                self.assertEqual(decide(self.rule, command=command), Decision.CONFIRM)

    def test_lets_routine_commands_through(self):
        for command in ["ls -la", "rm notes.txt", "git push origin feature", "git status", "pytest -x"]:
            with self.subTest(command=command):
                self.assertEqual(decide(self.rule, command=command), Decision.ALLOW)


class PathWithinTest(unittest.TestCase):
    def test_paths(self):
        rule = path_within("workspace")
        self.assertEqual(decide(rule, path="src/app.py"), Decision.ALLOW)
        self.assertEqual(decide(rule, path="../secrets.env"), Decision.DENY)
        self.assertEqual(decide(rule, path="src/../../etc/passwd"), Decision.DENY)


class PolicyTest(unittest.TestCase):
    def test_unknown_tool_is_denied(self):
        self.assertEqual(Policy({}).evaluate("shell", {}).decision, Decision.DENY)

    def test_deny_beats_confirm(self):
        def ask(_):
            return confirm_destructive()({"command": "rm -rf x"})

        def block(_):
            return read_only_sql()({"sql": "DROP TABLE x"})

        policy = Policy({"tool": [ask, block]})
        self.assertEqual(policy.evaluate("tool", {}).decision, Decision.DENY)

    def test_no_rules_means_allow(self):
        self.assertEqual(Policy({"tool": []}).evaluate("tool", {}).decision, Decision.ALLOW)


if __name__ == "__main__":
    unittest.main()
