"""A* navigation tests, independent of the optional visualization packages."""
from collections import deque
from itertools import product
import unittest

import warehouse_navigation as nav
from run import run


class WarehouseNavigationTests(unittest.TestCase):
    def test_astar_matches_bfs_shortest_path(self):
        for dock, target in product(nav.DOCKS, nav.DESTINATIONS.values()):
            with self.subTest(dock=dock,target=target):
                queue=deque([(dock,0)])
                seen={dock}
                while queue:
                    c,d=queue.popleft()
                    if c==target:
                        break
                    for nxt in nav.neighbors(c):
                        if nxt not in seen:
                            seen.add(nxt)
                            queue.append((nxt,d+1))
                route=nav.astar(dock,target)
                self.assertEqual(len(route)-1,d)
                self.assertEqual(route[0],dock)
                self.assertEqual(route[-1],target)

    def test_all_action_pairs_obstacle_free_and_safe(self):
        for x,y in product("ABW",repeat=2):
            with self.subTest(x=x,y=y):
                p=nav.plan_navigation(x,y)
                nav.validate_navigation(p)
                self.assertEqual(nav.unsafe_ticks(p),())
                self.assertEqual(tuple(r.action for r in p.routes),(x,y))
                for i,r in enumerate(p.routes):
                    self.assertEqual(r.cells[-1],nav.DOCKS[i])
                    self.assertGreaterEqual(r.wait_ticks,0)
                    if r.action!="W":
                        self.assertEqual(r.cells[r.arrival_tick],nav.DESTINATIONS[r.action])
                        self.assertEqual(r.cells[r.arrival_tick+1],nav.DESTINATIONS[r.action])

    def test_stationary_and_vertex_edge_conflicts(self):
        p=nav.plan_navigation("W","W")
        self.assertEqual(p.horizon,0)
        self.assertFalse(nav.safe_step((1,0),(0,0),[(0,0),(0,0)],1))
        self.assertFalse(nav.safe_step((1,0),(0,0),[(0,0),(1,0)],1))
        self.assertTrue(nav.safe_step((2,0),(2,1),[(0,0),(1,0)],1))

    def test_space_time_reservation_avoids_naive_conflicts(self):
        p=nav.plan_navigation("B","A")
        self.assertEqual(len(nav.independent_conflict_ticks("A",p)),2)
        self.assertEqual(nav.unsafe_ticks(p),())

    def test_production_rush_transition_navigation_only(self):
        for policy,expected in [("adaptive",("B","B")),("transfer",("A","B"))]:
            record=run(policy,0)[100]
            original=record.copy()
            plan=nav.plan_navigation(record["x"],record["y"])
            self.assertEqual(tuple(r.action for r in plan.routes),expected)
            self.assertEqual(record,original)
            self.assertEqual(nav.unsafe_ticks(plan),())

    def test_invalid_actions_and_obstacles(self):
        with self.assertRaises(ValueError):
            nav.plan_navigation("C","A")
        with self.assertRaises(ValueError):
            nav.astar((3,2),nav.DOCKS[0])
