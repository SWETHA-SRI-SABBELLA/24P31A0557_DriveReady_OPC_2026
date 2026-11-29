"""Local tests with an in-memory sheet; no API keys or network calls required."""
import unittest
import task


class FakeSheet:
    def __init__(self, headers=None, fail=False):
        self.headers = task.HEADERS.copy() if headers is None else headers
        self.rows = []
        self.fail = fail

    def row_values(self, row):
        return self.headers

    def append_row(self, row, value_input_option):
        assert value_input_option == "RAW"
        self.rows.append(row)
        if self.fail:
            raise ConnectionError("Simulated uncertain write")


class Day4Tests(unittest.TestCase):
    def setUp(self):
        task.reset_chat()
        task.ws = FakeSheet()

    def test_plural_price(self):
        self.assertEqual(task.price("  DOSAS  ", 3), "3 x dosa = Rs 105")

    def test_five_dosas(self):
        self.assertEqual(task.price("dosas", 5), "5 x dosa = Rs 175")

    def test_unknown_item(self):
        self.assertIn("not on", task.price("shawarma", 3))

    def test_zero_quantity(self):
        self.assertIn("positive", task.price("idli", 0))

    def test_coffees(self):
        self.assertEqual(task.availability("coffees"), "coffee is listed on our menu.")

    def test_general_hours(self):
        self.assertIn(task.HOURS, task.opening_hours())

    def test_specific_day_unconfirmed(self):
        self.assertIn("not confirmed", task.opening_hours("Sunday"))

    def test_preview_no_write(self):
        self.assertIn("CONFIRM", task.prepare_order("Priya", "idlis", 3, "25 Dec"))
        self.assertEqual(task.ws.rows, [])

    def test_invalid_orders(self):
        for name, item, qty, date in [("Ravi", "shawarma", 3, "Friday"),
                                      ("Ravi", "dosa", 2, " "),
                                      ("Ravi", "idli", 0, "Friday"),
                                      (" ", "idli", 3, "Friday")]:
            with self.subTest(item=item, qty=qty, date=date):
                self.assertIn("Invalid", task.prepare_order(name, item, qty, date))
                self.assertIsNone(task.pending_order)
                self.assertEqual(task.ws.rows, [])

    def test_exact_confirm_and_duplicate(self):
        task.prepare_order("Priya", "idlis", 3, "25 Dec")
        self.assertIn("saved successfully", task.chat("CONFIRM"))
        self.assertEqual(task.ws.rows, [["Priya", "idli", 3, "25 Dec", 60]])
        self.assertIn("no pending", task.chat("CONFIRM"))
        self.assertEqual(len(task.ws.rows), 1)

    def test_no_pending(self):
        self.assertIn("no pending", task.chat("CONFIRM"))
        self.assertEqual(task.ws.rows, [])

    def test_bad_headers(self):
        task.ws = FakeSheet(["wrong"])
        task.prepare_order("Priya", "idli", 3, "25 Dec")
        self.assertIn("Incorrect", task.chat("CONFIRM"))
        self.assertEqual(task.ws.rows, [])

    def test_uncertain_write_no_retry(self):
        task.ws = FakeSheet(fail=True)
        task.prepare_order("Priya", "idli", 3, "25 Dec")
        self.assertIn("could not be verified", task.chat("CONFIRM"))
        self.assertIn("no pending", task.chat("CONFIRM"))
        self.assertEqual(len(task.ws.rows), 1)

    def test_reset_clears_preview(self):
        task.prepare_order("Priya", "idli", 3, "25 Dec")
        task.reset_chat()
        self.assertIn("no pending", task.chat("CONFIRM"))
        self.assertEqual(task.ws.rows, [])


if __name__ == "__main__":
    unittest.main()
