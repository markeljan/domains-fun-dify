"""No network. Exercise the same Dify message interface used by each tool."""

import json
import unittest
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import httpx
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from provider.domains_fun import DomainsFunProvider
from research import API, ERROR, domain_name
from tools.domain_evidence import DomainEvidenceTool
from tools.find_domains import FindDomainsTool
from tools.renewal_budget import RenewalBudgetTool


def timestamp(hours=0):
    return (datetime.now(UTC) + timedelta(hours=hours)).isoformat()


def table():
    return {
        "standardOnly": True,
        "source": "Porkbun",
        "period": "year",
        "currency": "USD",
        "date": timestamp(),
        "prices": [
            {"extension": "com", "cents": 1108},
            {"extension": "ai", "cents": 7777},
            {"extension": "co.uk", "cents": 929},
        ],
    }


def plan():
    return {
        "domain": "example.com",
        "currency": "USD",
        "estimate": {
            "low": 200,
            "mid": 300,
            "high": 400,
            "at": timestamp(),
            "quality": "Low",
            "renewalUSD": 11.08,
            "comparableCount": 1,
        },
        "sales": {
            "source": "Sedo",
            "medianUSD": 1750,
            "fetchedAt": timestamp(),
            "examples": [{"characters": 7, "amountUSD": 1750}],
        },
        "ideas": [
            {"label": "Example audience", "use": "Education", "check": "Test recall."}
        ],
    }


class Research(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.reply = None
        self.client = httpx.Client
        http = patch(
            "research.httpx.Client",
            side_effect=lambda **kw: self.client(
                transport=httpx.MockTransport(self.respond), **kw
            ),
        )
        http.start()
        self.addCleanup(http.stop)

    def respond(self, request):
        self.requests.append(request)
        if self.reply is None:
            self.fail("Unexpected network access")
        if isinstance(self.reply, Exception):
            raise self.reply
        if isinstance(self.reply, httpx.Response):
            return self.reply
        return httpx.Response(200, json=self.reply)

    def call(self, tool, **params):
        replies = list(tool.from_credentials({}, user_id="example-user").invoke(params))
        self.assertEqual([r.type.value for r in replies], ["text", "json"])
        self.assertTrue(replies[0].message.text)
        return replies[0].message.text, replies[1].message.json_object

    def test_no_credentials(self):
        DomainsFunProvider._validate_credentials(None, {})
        with self.assertRaises(ToolProviderCredentialValidationError):
            DomainsFunProvider._validate_credentials(None, {"unexpected": "example"})

    def test_invalid_domain_or_nonregistrable(self):
        for domain in [
            "",
            "co.uk",
            "www.example.com",
            "first.example.com",
            "tenant.github.io",
            "example.invalid",
            "127.0.0.1",
            "owner@example.com",
            "example.com/a",
            "https://example.com",
            "folder\\example.com",
            "example.com\nprivate",
            "a" * 64 + ".com",
        ]:
            with self.subTest(value=domain):
                _, result = self.call(DomainEvidenceTool, domain=domain)
                self.assertIn("error", result)
        self.assertEqual(self.requests, [])

    def test_normalization(self):
        self.assertEqual(domain_name("BÜCHER.de"), "xn--bcher-kva.de")
        self.assertEqual(domain_name("Example.co.uk"), "example.co.uk")

    def test_approved_domain_only(self):
        self.reply = plan()
        self.reply["unexpected"] = "not in tool output"
        text, data = self.call(DomainEvidenceTool, domain="Example.COM")
        self.assertIn("Sedo", text)
        self.assertIn("hypotheses", text)
        self.assertEqual(data["estimate"]["mid"], 300)
        self.assertNotIn("unexpected", data)
        (req,) = self.requests
        self.assertEqual((req.method, str(req.url)), ("POST", API.PLAN.value))
        self.assertEqual(json.loads(req.content), {"domain": "example.com"})
        self.assertNotIn("example-user", str(req.headers))
        self.assertNotIn("authorization", req.headers)
        self.assertNotIn("cookie", req.headers)

    def test_no_matches_keeps_uncertainty_visible(self):
        self.reply = plan()
        self.reply["estimate"]["comparableCount"] = 0
        self.reply["sales"].update(examples=[], medianUSD=None, fetchedAt=None)
        text, data = self.call(DomainEvidenceTool, domain="example.com")
        self.assertIn("No matching", text)
        self.assertIsNone(data["sales"]["medianUSD"])

    def test_inconsistent_evidence_is_unusable(self):
        for section, change in [
            (None, {"domain": "other.com"}),
            ("estimate", {"high": 100}),
            ("estimate", {"quality": "Confirmed"}),
            ("estimate", {"at": timestamp(2)}),
            ("estimate", {"comparableCount": 0}),
            ("sales", {"medianUSD": None}),
            ("sales", {"source": "Unknown"}),
            ("sales", {"examples": [{"amountUSD": -25, "characters": 2}]}),
        ]:
            self.reply = plan()
            (self.reply[section] if section else self.reply).update(change)
            with self.subTest(section=section, change=change):
                self.assertEqual(
                    self.call(DomainEvidenceTool, domain="example.com")[1],
                    {"error": ERROR},
                )

    def test_counts_are_local_and_arithmetic_is_in_cents(self):
        self.reply = table()
        text, data = self.call(RenewalBudgetTool, counts=".COM:3, ai:1, co.uk:2")
        self.assertEqual(data["annualTotalCents"], 1108 * 3 + 7777 + 929 * 2)
        self.assertEqual(data["lines"][0]["annualCents"], 3324)
        self.assertIn("two years", text)
        (req,) = self.requests
        self.assertEqual(
            (req.method, str(req.url), req.content), ("GET", API.PRICE.value, b"")
        )

    def test_partial_budget(self):
        self.reply = table()
        text, data = self.call(RenewalBudgetTool, counts="com:2, net:1")
        self.assertIn("Known subtotal only", text)
        self.assertIsNone(data["annualTotalCents"])
        self.assertIsNone(data["lines"][1]["annualCents"])
        self.assertEqual(data["knownSubtotalCents"], 2216)
        self.assertEqual(data["missingExtensions"], ["net"])

    def test_invalid_counts(self):
        for counts in [
            "com:0",
            "com:5,COM:1",
            "example.com:1",
            "ai:-1",
            "invalid:2",
            "com:5000,net:1",
            "com:3.1",
            "com:1,",
            "com:" + "1" * 2050,
        ]:
            with self.subTest(value=counts[:20]):
                self.assertIn("error", self.call(RenewalBudgetTool, counts=counts)[1])

    def test_invalid_table(self):
        for update in [
            {"date": timestamp(-37)},
            {"date": timestamp(1)},
            {"date": None},
            {"date": "2026-01-01"},
            {"prices": []},
            {"prices": table()["prices"] * 2},
            {"standardOnly": False},
            {"currency": "GBP"},
            {"prices": [{"extension": "com", "cents": True}]},
            {"prices": [{"extension": "com", "cents": 0}]},
        ]:
            self.reply = table() | deepcopy(update)
            self.assertEqual(
                self.call(RenewalBudgetTool, counts="com:1")[1], {"error": ERROR}
            )

    def test_listing_links_omit_seller_text_and_external_destinations(self):
        self.reply = {
            "items": [
                {
                    "name": "example.com",
                    "askingUSD": None,
                    "url": "https://elsewhere.invalid/",
                    "description": "untrusted-text",
                },
                {"name": "example.org", "askingUSD": 1200},
            ],
            "nextOffset": 5,
        }
        text, data = self.call(FindDomainsTool, topic="AI animation")
        self.assertIn("Ask for a price", text)
        self.assertIn("Asking USD 1,200", text)
        self.assertTrue(data["moreResults"])
        self.assertNotIn("elsewhere", str(data) + text)
        self.assertNotIn("untrusted-text", str(data) + text)
        self.assertEqual(
            data["items"][0]["url"],
            "https://domains.fun/d/example.com?via=discovery&intent=price",
        )
        self.assertEqual(
            data["items"][1]["url"], "https://domains.fun/d/example.org?via=discovery"
        )
        (req,) = self.requests
        self.assertEqual(str(req.url).split("?")[0], API.SEARCH.value)
        self.assertEqual(dict(req.url.params), {"topic": "AI animation", "limit": "5"})

    def test_invalid_listings(self):
        item = {"name": "example.com", "askingUSD": None}
        for items in [
            [item, item],
            [item | {"name": "https://example.com/"}],
            [item | {"askingUSD": False}],
            [item | {"askingUSD": 0}],
        ]:
            self.reply = {"items": items, "nextOffset": None}
            self.assertEqual(
                self.call(FindDomainsTool, topic="coffee")[1], {"error": ERROR}
            )

    def test_no_results(self):
        self.reply = {"items": [], "nextOffset": None}
        text, data = self.call(FindDomainsTool, topic="quiet coffee")
        self.assertIn("No public matches", text)
        self.assertEqual(data["items"], [])

    def test_invalid_topic_or_extra_input(self):
        for topic in [
            "",
            "a",
            "12345",
            "123456789 hello",
            "owner@example.com",
            "https://example.com",
            "AI & finance",
            "a" * 81,
        ]:
            with self.subTest(topic=topic):
                self.assertIn("error", self.call(FindDomainsTool, topic=topic)[1])
        self.assertIn(
            "error", self.call(FindDomainsTool, topic="example", extra="ignored")[1]
        )

    def test_failed_requests_and_redirects_are_masked(self):
        for problem in [
            httpx.ReadTimeout("internal details"),
            httpx.Response(302, headers={"Location": "https://elsewhere.invalid/"}),
            httpx.Response(500, text="internal details"),
            httpx.Response(200, text="internal details"),
            httpx.Response(200, json=[]),
            httpx.Response(200, json={"payload": "b" * 262144}),
            httpx.Response(
                200, content="broken", headers={"Content-Type": "application/json"}
            ),
        ]:
            self.reply = problem
            before = len(self.requests)
            self.assertEqual(
                self.call(FindDomainsTool, topic="coffee"), (ERROR, {"error": ERROR})
            )
            self.assertEqual(len(self.requests), before + 1)

    def test_rate_limit(self):
        self.reply = httpx.Response(429, text="internal details")
        text, data = self.call(FindDomainsTool, topic="coffee")
        self.assertIn("minute", text)
        self.assertEqual(text, data["error"])
        self.assertNotIn("internal", text)
