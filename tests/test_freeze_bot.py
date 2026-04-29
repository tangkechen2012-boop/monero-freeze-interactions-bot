import unittest

from freeze_bot import parse_freeze_events


class FreezeBotTests(unittest.TestCase):
    def test_parse_outer_freeze_account(self):
        transaction = {
            "slot": 42,
            "transaction": {
                "message": {
                    "instructions": [
                        {
                            "programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
                            "parsed": {
                                "type": "freezeAccount",
                                "info": {
                                    "account": "acct",
                                    "mint": "mint",
                                    "authority": "auth",
                                },
                            },
                        }
                    ]
                }
            },
            "meta": {},
        }

        events = parse_freeze_events("sig", transaction)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].signature, "sig")
        self.assertEqual(events[0].slot, 42)
        self.assertEqual(events[0].account, "acct")
        self.assertIn("#Monero", events[0].message())

    def test_parse_inner_freeze_account(self):
        transaction = {
            "transaction": {"message": {"instructions": []}},
            "meta": {
                "innerInstructions": [
                    {
                        "instructions": [
                            {
                                "programId": "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb",
                                "parsed": {
                                    "type": "freezeAccount",
                                    "info": {"account": "acct2", "mint": "mint2"},
                                },
                            }
                        ]
                    }
                ]
            },
        }

        events = parse_freeze_events("sig2", transaction)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].mint, "mint2")

    def test_ignores_non_freeze_instruction(self):
        transaction = {
            "transaction": {
                "message": {
                    "instructions": [
                        {
                            "programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
                            "parsed": {"type": "transfer", "info": {}},
                        }
                    ]
                }
            },
            "meta": {},
        }

        self.assertEqual(parse_freeze_events("sig", transaction), [])


if __name__ == "__main__":
    unittest.main()
