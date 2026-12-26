"""Read-only domain research. Every network destination is a fixed public API."""

import json
import re
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Annotated, Any, Literal

import httpx
import idna
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from publicsuffixlist import PublicSuffixList
from pydantic import BaseModel, ConfigDict, Field, ValidationError

# Two views of the bundled list make tenant suffixes such as github.io out
# of scope without contacting an external resolver or the submitted domain.
ICANN = PublicSuffixList(accept_unknown=False, only_icann=True)
SUFFIXES = PublicSuffixList(accept_unknown=False)
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
HOST = re.compile(rf"{LABEL}(?:\.{LABEL})*")
TOPIC = re.compile(r"[a-zA-Z0-9]+(?:[ -][a-zA-Z0-9]+)*")
BUDGET = re.compile(rf"\.?({LABEL}(?:\.{LABEL})*)\s*:\s*([1-9][0-9]{{0,3}})")
ERROR = "No reliable data came back. Try the lookup again later."
DOMAIN_HELP = "Enter one public root domain such as example.com without a URL, email or subdomain."
COUNT_HELP = (
    "Use up to 50 different extensions and 5,000 domains, like com:3, ai:1, co.uk:2."
)
TOPIC_HELP = (
    "Enter a public use case in 2–80 English letters, numbers, spaces or hyphens."
)


class InputIssue(Exception):
    """A message written here, never raw input or a remote error."""


class DataIssue(Exception):
    pass


class API(Enum):
    PLAN = "https://domains.fun/api/v1/plan?evidence=summary"
    PRICE = "https://domains.fun/api/v1/renewal-prices"
    SEARCH = "https://domains.fun/api/v1/listings"


def lookup(api: API, value: str | None = None) -> dict:
    if api is API.PLAN:
        args = {"json": {"domain": value}}
    elif api is API.SEARCH:
        args = {"params": {"topic": value, "limit": 5}}
    elif api is API.PRICE and value is None:
        args = {}
    else:
        raise DataIssue
    headers = {"Accept": "application/json", "User-Agent": "domains-fun-dify/1.0.0"}
    with (
        httpx.Client(
            timeout=httpx.Timeout(8.0, connect=4.0),
            follow_redirects=False,
            headers=headers,
        ) as client,
        client.stream(
            "POST" if api is API.PLAN else "GET", api.value, **args
        ) as response,
    ):
        if response.status_code == 429:
            raise InputIssue(
                "The shared request limit was reached. Wait a minute before trying again."
            )
        if response.status_code == 400 and api is not API.PRICE:
            raise InputIssue(DOMAIN_HELP if api is API.PLAN else TOPIC_HELP)
        if (
            response.status_code != 200
            or response.headers.get("content-type", "")
            .partition(";")[0]
            .strip()
            .lower()
            != "application/json"
        ):
            raise DataIssue
        body = bytearray()
        for chunk in response.iter_bytes(chunk_size=8192):
            if len(body) + len(chunk) > 256 * 1024:
                raise DataIssue
            body.extend(chunk)
    result = json.loads(body)
    if not isinstance(result, dict):
        raise DataIssue
    return result


def domain_name(value: object) -> str:
    if not isinstance(value, str) or not 3 <= len(value) <= 253:
        raise InputIssue(DOMAIN_HELP)
    try:
        name = idna.encode(value.strip().lower(), uts46=False).decode("ascii")
    except (idna.IDNAError, UnicodeError):
        raise InputIssue(DOMAIN_HELP) from None
    if (
        not HOST.fullmatch(name)
        or name.startswith("www.")
        or ICANN.privatesuffix(name) != name
        or SUFFIXES.privatesuffix(name) != name
    ):
        raise InputIssue(DOMAIN_HELP)
    return name


def count_rows(value: object) -> dict[str, int]:
    if not isinstance(value, str) or not 3 <= len(value) <= 2048 or not value.isascii():
        raise InputIssue(COUNT_HELP)
    counts: dict[str, int] = {}
    for part in value.lower().split(","):
        match = BUDGET.fullmatch(part.strip())
        if not match:
            raise InputIssue(COUNT_HELP)
        extension, count = match.groups()
        if (
            extension in counts
            or len(extension) > 120
            or not ICANN.is_public(extension)
        ):
            raise InputIssue(COUNT_HELP)
        counts[extension] = int(count)
    if len(counts) > 50 or sum(counts.values()) > 5000:
        raise InputIssue(COUNT_HELP)
    return counts


class Record(BaseModel):
    model_config = ConfigDict(strict=True, allow_inf_nan=False, extra="ignore")


Money = Annotated[float, Field(gt=0, le=100_000_000)]
Text = Annotated[
    str, Field(min_length=1, max_length=440, pattern=r"^[^<>\r\n\x00-\x1f]+$")
]


class Estimate(Record):
    low: Money
    mid: Money
    high: Money
    quality: Literal["Low", "Medium", "High"]
    at: str
    renewalUSD: Money | None
    comparableCount: int = Field(ge=0, le=10000)


class Example(Record):
    characters: int = Field(ge=1, le=63)
    amountUSD: int = Field(ge=50, le=20_000_000)


class Sales(Record):
    source: Literal["Sedo"]
    medianUSD: Money | None
    fetchedAt: str | None
    examples: list[Example] = Field(max_length=4)


class Idea(Record):
    label: Text
    use: Text
    check: Text


class Plan(Record):
    domain: str
    currency: Literal["USD"]
    estimate: Estimate
    sales: Sales
    ideas: list[Idea] = Field(max_length=3)


class Rate(Record):
    extension: str = Field(max_length=120)
    cents: int = Field(gt=0, le=99_999_999_999)


class Table(Record):
    source: Literal["Porkbun"]
    currency: Literal["USD"]
    period: Literal["year"]
    standardOnly: bool
    date: str | None
    prices: list[Rate] = Field(max_length=5000)


class Listing(Record):
    name: str
    askingUSD: int | None = Field(gt=0, le=100_000_000)


class Listings(Record):
    items: list[Listing] = Field(max_length=5)
    nextOffset: int | None = Field(ge=1)


def stamp(raw: str, check_price: bool = False) -> str:
    parsed = datetime.fromisoformat(raw)
    if parsed.tzinfo is None:
        raise DataIssue
    moment = parsed.astimezone(UTC)
    age = datetime.now(UTC) - moment
    if age < timedelta(minutes=-1) or (check_price and age > timedelta(hours=36)):
        raise DataIssue
    return moment.isoformat()


def evidence(raw: object) -> tuple[str, dict]:
    name = domain_name(raw)
    plan = Plan.model_validate(lookup(API.PLAN, name))
    e, s = plan.estimate, plan.sales
    if (
        plan.domain != name
        or not e.low <= e.mid <= e.high
        or len(s.examples) > e.comparableCount
    ):
        raise DataIssue
    if bool(e.comparableCount) != (s.medianUSD is not None):
        raise DataIssue
    e.at = stamp(e.at)
    if s.fetchedAt:
        s.fetchedAt = stamp(s.fetchedAt)
    lines = [
        f"{name} · estimated USD {e.low:,.0f}–{e.high:,.0f}, midpoint {e.mid:,.0f}. The evidence rating is {e.quality}."
    ]
    if e.comparableCount:
        lines.append(
            f"{e.comparableCount} reported sales on Sedo matched extension and approximate length. Median USD {s.medianUSD:,.2f}."
        )
    else:
        lines.append("No matching reported sales. Treat this estimate with caution.")
    if plan.ideas:
        lines.append(
            "Potential audiences include "
            + ", ".join(i.label for i in plan.ideas)
            + "."
        )
    note = "Buyer ideas are hypotheses. This estimate confirms no sale, ownership, availability or buyer interest."
    lines.append(note)
    method = "https://domains.fun/methodology"
    lines.append(method)
    return "\n".join(lines), {**plan.model_dump(), "method": method, "caution": note}


def dollars(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def budget(raw: object) -> tuple[str, dict]:
    counts = count_rows(raw)
    table = Table.model_validate(lookup(API.PRICE))
    if not table.standardOnly or not table.date or not table.prices:
        raise DataIssue
    as_of = stamp(table.date, check_price=True)
    prices = {r.extension: r.cents for r in table.prices}
    if len(prices) != len(table.prices):
        raise DataIssue
    rows = []
    unknown = []
    subtotal = 0
    for ext, n in counts.items():
        rate = prices.get(ext)
        if rate is None:
            unknown.append(ext)
        else:
            subtotal += rate * n
        rows.append(
            {
                "extension": ext,
                "count": n,
                "unitCents": rate,
                "annualCents": rate * n if rate is not None else None,
            }
        )
    total = None if unknown else subtotal
    text = [
        ("Known subtotal only" if unknown else "Annual estimate")
        + f" · USD {dollars(subtotal)} at standard Porkbun rates on {as_of[:10]}."
    ]
    for row in rows:
        cost = row["annualCents"]
        text.append(
            f".{row['extension']} × {row['count']} — "
            + ("rate unavailable" if cost is None else "USD " + dollars(cost))
        )
    note = "Standard USD rates per year. Your registrar, taxes, premium names and billing periods can change the bill."
    if "ai" in counts:
        note += " Porkbun bills .ai for at least two years."
    text.append(note)
    return "\n".join(text), {
        "source": "Porkbun",
        "asOf": as_of,
        "currency": "USD",
        "annualTotalCents": total,
        "knownSubtotalCents": subtotal,
        "missingExtensions": unknown,
        "lines": rows,
        "caution": note,
    }


def matches(raw: object) -> tuple[str, dict]:
    if (
        not isinstance(raw, str)
        or not 2 <= len(raw.strip()) <= 80
        or len(raw) > 96
        or not TOPIC.fullmatch(raw.strip())
    ):
        raise InputIssue(TOPIC_HELP)
    topic = raw.strip()
    if not re.search("[A-Za-z]", topic) or re.search("[0-9]{6}", topic):
        raise InputIssue(TOPIC_HELP)
    results = Listings.model_validate(lookup(API.SEARCH, topic))
    rows = []
    for item in results.items:
        try:
            name = domain_name(item.name)
        except InputIssue:
            raise DataIssue from None
        if name != item.name or any(r["name"] == name for r in rows):
            raise DataIssue
        # Seller text and arbitrary hrefs are intentionally omitted.
        url = f"https://domains.fun/d/{name}?via=discovery"
        if item.askingUSD is None:
            url += "&intent=price"
        rows.append({"name": name, "askingUSD": item.askingUSD, "url": url})
    text = (
        ["Current public listings. An asking price does not guarantee a sale."]
        if rows
        else [
            "No public matches. Try a shorter topic. This does not establish registration availability."
        ]
    )
    for row in rows:
        amount = row["askingUSD"]
        price = "Ask for a price" if amount is None else f"Asking USD {amount:,}"
        text.append(f"{row['name']} · {price}\n{row['url']}")
    if results.nextOffset is not None:
        text.append("More results exist. Narrow the topic to refine the list.")
    return "\n".join(text), {
        "items": rows,
        "moreResults": results.nextOffset is not None,
    }


def invoke(
    tool: Tool, action, field: str, params: dict[str, Any]
) -> Generator[ToolInvokeMessage]:
    try:
        if set(params) != {field}:
            raise InputIssue("Supply just the single field shown in this tool.")
        text, data = action(params[field])
    except InputIssue as exc:
        text = str(exc)
        data = {"error": text}
    except (DataIssue, ValueError, ValidationError, httpx.HTTPError, RecursionError):
        text = ERROR
        data = {"error": text}
    yield tool.create_text_message(text)
    yield tool.create_json_message(data)
