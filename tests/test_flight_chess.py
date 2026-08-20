import copy
import pathlib
import tempfile
import unittest
from unittest import mock

import flight_chess
import server


class FlightChessTests(unittest.TestCase):
    def setUp(self):
        self.original_state = copy.deepcopy(flight_chess.STATE)
        self.original_file = flight_chess.STATE_FILE
        self.temp = tempfile.TemporaryDirectory()
        flight_chess.STATE_FILE = pathlib.Path(self.temp.name) / "state.json"
        flight_chess._start("couple")

    def tearDown(self):
        flight_chess.STATE.clear()
        flight_chess.STATE.update(self.original_state)
        flight_chess.STATE_FILE = self.original_file
        self.temp.cleanup()

    def call(self, name, arguments=None, rid=20):
        return server.handle({
            "jsonrpc": "2.0",
            "id": rid,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments or {}},
        })["result"]

    def test_all_five_flight_tools_are_listed(self):
        response = server.handle({"jsonrpc": "2.0", "id": 10, "method": "tools/list"})
        names = [tool["name"] for tool in response["result"]["tools"]]
        self.assertEqual(names[0], "render_thinking_block")
        self.assertEqual(set(names[1:]), {
            "start_flight_chess", "record_kara_roll", "roll_for_yanchuan",
            "switch_flight_chess_version", "get_flight_chess_status",
        })

    def test_kara_roll_and_back_cell(self):
        result = self.call("record_kara_roll", {"steps": 3})
        game = result["structuredContent"]["game"]
        self.assertEqual(game["karaPos"], 1)
        self.assertEqual(game["turn"], "yanchuan")
        self.assertIn("后退 2 格", result["content"][0]["text"])

    def test_yanchuan_roll_is_generated_by_tool(self):
        self.call("record_kara_roll", {"steps": 1})
        with mock.patch("flight_chess.random.randint", return_value=6):
            result = self.call("roll_for_yanchuan")
        game = result["structuredContent"]["game"]
        self.assertEqual(game["lastEvent"]["steps"], 6)
        self.assertEqual(game["yanchuanPos"], 6)
        self.assertEqual(game["turn"], "kara")

    def test_switch_version_can_keep_or_reset_positions(self):
        self.call("record_kara_roll", {"steps": 2})
        kept = self.call("switch_flight_chess_version", {
            "version": "love", "keep_positions": True,
        })["structuredContent"]["game"]
        self.assertEqual(kept["karaPos"], 2)
        reset = self.call("switch_flight_chess_version", {
            "version": "maid", "keep_positions": False,
        })["structuredContent"]["game"]
        self.assertEqual((reset["karaPos"], reset["yanchuanPos"]), (0, 0))

    def test_turn_order_is_enforced(self):
        result = self.call("roll_for_yanchuan")
        self.assertTrue(result["isError"])
        self.assertIn("轮到Kara", result["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
