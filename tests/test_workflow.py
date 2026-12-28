"""Test the exact Dify Code step offline with a fixed, synthetic rate table."""

import hashlib
import json
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

import yaml


def checked_workflow():
    path = Path(__file__).resolve().parents[1] / "examples" / "domain-renewals.dify.yml"
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    graph = spec["workflow"]["graph"]
    nodes = [n["data"] for n in graph["nodes"]]
    source = nodes[2]["code"]
    # Review the source and run it on Dify before accepting a new fingerprint.
    verified = "4d97370ee00cb92b188dd619c744c0fa2a803142941adc86cac16e5884d0e652"
    if hashlib.sha256(source.encode()).hexdigest() != verified:
        raise ValueError("Review changes to the Dify calculation before testing it")
    module = {}
    exec(compile(source, str(path), "exec"), module)
    return spec, nodes, module["main"]


SPEC, NODES, calculate = checked_workflow()
SAMPLE = "com:3, ai:1, co.uk:2"


def table():
    return {
        "date": datetime.now(UTC).isoformat(),
        "standardOnly": True,
        "source": "Porkbun",
        "currency": "USD",
        "period": "year",
        "prices": [
            {"extension": "com", "cents": 1181},
            {"extension": "ai", "cents": 8270},
            {"extension": "co.uk", "cents": 566},
        ],
    }


def run(counts=SAMPLE, **overrides):
    return calculate(counts, json.dumps({**table(), **overrides}), 200)


class Workflow(unittest.TestCase):
    def test_anonymous_fixed_price_request(self):
        self.assertEqual(SPEC["dependencies"], [])
        self.assertEqual(SPEC["workflow"]["environment_variables"], [])
        self.assertEqual(
            [node["type"] for node in NODES], ["start", "http-request", "code", "end"]
        )
        self.assertEqual(NODES[0]["variables"][0]["default"], SAMPLE)
        request = NODES[1]
        self.assertEqual(request["method"], "get")
        self.assertEqual(request["url"], "https://domains.fun/api/v1/renewal-prices")
        self.assertEqual(request["authorization"], {"type": "no-auth", "config": None})
        self.assertEqual(request["params"], "")
        self.assertEqual(request["headers"], "Accept:application/json")
        self.assertEqual(request["body"], {"type": "none", "data": []})
        self.assertIs(request["ssl_verify"], True)
        self.assertFalse(request["retry_config"]["retry_enabled"])

    def test_six_domains(self):
        expected = run()
        self.assertIn("USD 129.45", expected["budget"])
        self.assertIn("at least two years", expected["budget"])
        for counts in (SAMPLE, " .COM: 3, ai:1, .Co.Uk :2 "):
            result = run(counts)["breakdown"][0]
            self.assertEqual(result["annualTotalCents"], 12945)
            self.assertEqual(result["knownSubtotalCents"], 12945)
            self.assertEqual(
                [line["annualCents"] for line in result["lines"]], [3543, 8270, 1132]
            )
            self.assertEqual(result["missingExtensions"], [])

    def test_missing_rate_is_unknown(self):
        for counts, known in (("com:1, gov:2", 1181), ("gov:2", 0)):
            result = run(counts)
            self.assertIn("Known subtotal only", result["budget"])
            data = result["breakdown"][0]
            self.assertIsNone(data["annualTotalCents"])
            self.assertIsNone(data["lines"][-1]["unitCents"])
            self.assertIsNone(data["lines"][-1]["annualCents"])
            self.assertEqual(data["knownSubtotalCents"], known)
            self.assertEqual(data["missingExtensions"], ["gov"])

    def test_no_quote_or_input_echo_for_invalid_counts(self):
        for counts in (
            "",
            "example.com:3",
            "com:0",
            "ai:1.0",
            "com:3,.COM:3",
            "ai:5001",
            "com:5000,net:1",
            " .ai:1,",
            "ai:1 " + " " * 2048,
            "com:３",
            None,
        ):
            with self.subTest(counts=str(counts)[:26]):
                result = run(counts)
                self.assertEqual(result["breakdown"], [])
                self.assertIn("Use counts only", result["budget"])
                self.assertNotIn("example.com", result["budget"])
        self.assertEqual(run("com:5000")["breakdown"][0]["annualTotalCents"], 5905000)

    def test_no_quote_for_bad_or_stale_rates(self):
        now = datetime.now(UTC)
        for update in [
            {"date": (now - timedelta(hours=37)).isoformat()},
            {"date": (now + timedelta(minutes=5)).isoformat()},
            {"date": "yesterday"},
            {"date": None},
            {"prices": []},
            {"source": "other"},
            {"currency": "EUR"},
            {"standardOnly": False},
            {"period": "month"},
            {"prices": table()["prices"] * 2},
        ]:
            self.assertEqual(run(**update)["breakdown"], [])
        for cents in (0, -1, True, 1.5, "1", None, 100000000000):
            self.assertEqual(
                run(prices=[{"extension": "com", "cents": cents}])["breakdown"], []
            )
        for body, status in [
            ("{}", 429),
            ("bad", 200),
            ("html", 503),
            (" " * 262145, 200),
        ]:
            self.assertEqual(calculate(SAMPLE, body, status)["breakdown"], [])
