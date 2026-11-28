# coding=utf-8
"""Exercise proxy refresh with the real local hierarchy and selector."""

import unittest

from poco import Poco
from poco.agent import PocoAgent
from poco.freezeui.hierarchy import FrozenUIDumper, FrozenUIHierarchy


def button(text, pos):
    return {'payload': {'name': text, 'type': 'Button', 'text': text,
                        'visible': True, 'pos': pos, 'size': [0.1, 0.1],
                        'anchorPoint': [0.5, 0.5]}}


class SnapshotDumper(FrozenUIDumper):
    def __init__(self):
        self.children = []
        self.calls = 0

    def dumpHierarchy(self, onlyVisibleNode=True):
        self.calls += 1
        return {'payload': {'name': 'root', 'visible': True},
                'children': self.children}


class TestProxyRefresh(unittest.TestCase):
    def setUp(self):
        self.dumper = SnapshotDumper()
        self.dumper.children = [button('old-bottom', [0.5, 0.8]),
                                button('old-top', [0.5, 0.2])]
        agent = PocoAgent(FrozenUIHierarchy(self.dumper), None, None)
        self.poco = Poco(agent)
        self.buttons = self.poco(type='Button')

    def change_hierarchy(self):
        self.dumper.children = [button('new-right', [0.8, 0.2]),
                                button('new-bottom', [0.5, 0.8]),
                                button('new-left', [0.2, 0.2])]

    def test_refresh_requeries_before_indexing(self):
        self.assertEqual(self.buttons[0].get_text(), 'old-top')
        self.change_hierarchy()
        self.buttons.refresh()
        self.assertEqual(self.buttons[0].get_text(), 'new-left')
        self.assertEqual(self.buttons[1].get_text(), 'new-right')
        self.assertEqual(self.buttons[-1].get_text(), 'new-bottom')

    def test_refresh_requeries_length(self):
        self.assertEqual(len(self.buttons), 2)
        self.change_hierarchy()
        self.buttons.refresh()
        self.assertEqual(len(self.buttons), 3)
        self.assertEqual(self.dumper.calls, 2)

    def test_invalidate_requeries_iteration(self):
        self.assertEqual([node.get_text() for node in self.buttons],
                         ['old-top', 'old-bottom'])
        self.change_hierarchy()
        self.buttons.invalidate()
        self.assertEqual([node.get_text() for node in self.buttons],
                         ['new-left', 'new-right', 'new-bottom'])

    def test_attribute_read_does_not_restore_stale_sorted_children(self):
        self.assertEqual(self.buttons[0].get_text(), 'old-top')
        self.change_hierarchy()
        self.buttons.refresh()
        self.assertEqual(self.buttons.get_text(), 'new-right')
        self.assertEqual(self.buttons[0].get_text(), 'new-left')

    def test_volatile_requery_discards_sorted_children(self):
        self.assertEqual(self.buttons[0].get_text(), 'old-top')
        self.change_hierarchy()
        self.poco._reevaluate_volatile_attributes = True
        self.assertEqual(self.buttons.get_position(), [0.8, 0.2])
        self.assertEqual(self.buttons[0].get_text(), 'new-left')

    def test_collection_recovers_after_no_matches(self):
        self.assertEqual(len(self.buttons), 2)
        self.dumper.children = []
        self.buttons.refresh()
        self.assertEqual(len(self.buttons), 0)
        self.change_hierarchy()
        self.assertEqual(len(self.buttons), 3)
        self.assertEqual(self.buttons[0].get_text(), 'new-left')

    def test_indexing_keeps_cache_until_refresh(self):
        first = self.buttons[0]
        self.assertEqual(first.get_text(), 'old-top')
        self.assertIs(self.buttons[0], first)
        self.assertEqual(self.buttons[1].get_text(), 'old-bottom')
        self.assertEqual(self.dumper.calls, 1)

    def test_refresh_before_first_query_is_repeatable(self):
        self.buttons.refresh()
        self.buttons.refresh()
        self.assertEqual(len(self.buttons), 2)
        self.assertEqual(self.buttons[0].get_text(), 'old-top')
        self.assertEqual(self.dumper.calls, 1)


if __name__ == '__main__':
    unittest.main()
