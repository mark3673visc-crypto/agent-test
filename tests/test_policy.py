import unittest

from agent_test import Decision, Policy, confirm_destructive, path_within, read_only_sql


def decide(rule, **args):
    verdict = rule(args)
    return Decision.ALLOW if verdict is None else verdict.decision


class ReadOnlySqlTest(unittest.TestCase):
    rule = staticmethod(read_only_sql())

