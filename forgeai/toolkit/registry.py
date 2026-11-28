"""Tool registry the factory chooses from. Every tool declares risk flags (lethal-trifecta style) and a
strict argument schema; the runtime only exposes tools the agent definition attached."""
from __future__ import annotations

import ast
import datetime as dt
import math
import operator as op
import re
from dataclasses import dataclass, field
from typing import Any, Callable

import httpx


@dataclass
class ToolSpec:
    name: str
    description: str
    args_doc: str
    run: Callable[[dict, "ToolContext"], Any]
    private_data: bool = False
    untrusted_content: bool = False
    external_send: bool = False


@dataclass
class ToolContext:
    tables: dict[str, Any] = field(default_factory=dict)  # name -> (columns, rows)
    _con: Any = None
    today: dt.date | None = None  # pinned date for reproducible evals

    def con(self):
        if self._con is None:
            import duckdb

            self._con = duckdb.connect(":memory:")
            for name, (cols, rows) in self.tables.items():
                self._con.execute(
                    f'CREATE TABLE "{name}" (' + ", ".join(f'"{c}" VARCHAR' for c in cols) + ")"
                )
                if rows:
                    self._con.executemany(
                        f'INSERT INTO "{name}" VALUES (' + ",".join("?" * len(cols)) + ")", rows
                    )
                # typed view: numeric-looking columns cast to DOUBLE
                casts = []
                for c in cols:
                    vals = [r[cols.index(c)] for r in rows if r[cols.index(c)] != ""]
                    ident = re.search(r"(code|_id$|^id$|ref|sku|number|_no$|zip|phone|pin)", c, re.I) or (
                        vals and all(re.fullmatch(r"\d{5,}", v) for v in vals) and len({len(v) for v in vals}) == 1)
                    if vals and not ident and all(re.fullmatch(r"-?\d+(\.\d+)?", v.replace(",", "")) for v in vals):
                        casts.append(f'TRY_CAST(REPLACE("{c}", \',\', \'\') AS DOUBLE) AS "{c}"')
                    else:
                        casts.append(f'"{c}"')
                self._con.execute(f'CREATE VIEW "{name}_v" AS SELECT {", ".join(casts)} FROM "{name}"')
        return self._con

    def schema_card(self) -> str:
        lines = []
        for name, (cols, rows) in self.tables.items():
            lines.append(f'Table "{name}_v" ({len(rows)} rows). Columns: ' + ", ".join(cols))
        return "\n".join(lines)


# ---------------- csv_lookup ----------------
_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|create|alter|attach|detach|copy|pragma|install|load|export|import|call|set|"
    r"read_csv|read_parquet|read_json|glob|httpfs|system|getenv)\b", re.I)


def _validate_sql(sql: str) -> str:
    s = sql.strip().rstrip(";").strip()
    if ";" in s:
        raise ValueError("only one statement allowed")
    if not re.match(r"^(select|with)\b", s, re.I):
        raise ValueError("only SELECT queries are allowed")
    if _FORBIDDEN.search(s):
        raise ValueError("forbidden keyword in query")
    return s


def csv_lookup(args: dict, ctx: ToolContext):
    con = ctx.con()
    if args.get("code") or args.get("value"):
        val = str(args.get("code") or args.get("value")).strip()
        hits = []
        for name, (cols, _rows) in ctx.tables.items():
            where = " OR ".join(f'LOWER("{c}") = LOWER(?)' for c in cols)
            rows = con.execute(f'SELECT * FROM "{name}" WHERE {where} LIMIT 10', [val] * len(cols)).fetchall()
            hits += [dict(zip(cols, r)) | {"_table": name} for r in rows]
        if not hits:  # contains-match on text columns as a fallback, clearly labelled
            for name, (cols, _rows) in ctx.tables.items():
                where = " OR ".join(f'LOWER("{c}") LIKE LOWER(?)' for c in cols)
                rows = con.execute(f'SELECT * FROM "{name}" WHERE {where} LIMIT 8', [f"%{val}%"] * len(cols)).fetchall()
                hits += [dict(zip(cols, r)) | {"_table": name, "_match": "partial"} for r in rows]
        return {"rows": hits[:10], "exact": bool(hits) and all("_match" not in h for h in hits)}
    if args.get("sql"):
        sql = _validate_sql(str(args["sql"]))
        cur = con.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(50)
        return {"columns": cols, "rows": [list(r) for r in rows]}
    raise ValueError("csv_lookup needs 'code' (exact value lookup) or 'sql' (one SELECT over the *_v views)")


# ---------------- calculator ----------------
_OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.Pow: op.pow,
        ast.Mod: op.mod, ast.FloorDiv: op.floordiv, ast.USub: op.neg, ast.UAdd: op.pos}
_FUNCS = {"round": round, "min": min, "max": max, "abs": abs, "sqrt": math.sqrt, "ceil": math.ceil, "floor": math.floor}


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        a, b = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(b) > 12:
            raise ValueError("exponent too large")
        return _OPS[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
        return _FUNCS[node.func.id](*[_eval(a) for a in node.args])
    raise ValueError("unsupported expression")


def calculator(args: dict, ctx: ToolContext):
    expr = str(args.get("expression", "")).replace(",", "").replace("%", "/100")
    expr = expr.replace("×", "*").replace("x ", "* ").replace("^", "**")
    if len(expr) > 200:
        raise ValueError("expression too long")
    val = _eval(ast.parse(expr, mode="eval"))
    return {"expression": args.get("expression"), "result": round(val, 6) if isinstance(val, float) else val}


# ---------------- current_date ----------------
def _parse_date(s: str) -> dt.date:
    s = str(s).strip()
    for fmt in ("%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%B %d, %Y", "%d/%m/%Y"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"unrecognised date {s!r}; use YYYY-MM-DD")


def current_date(args: dict, ctx: ToolContext):
    today = ctx.today or dt.date.today()
    opn = (args.get("op") or "today").lower()
    if opn == "today":
        return {"today": today.isoformat(), "weekday": today.strftime("%A")}
    if opn == "add_days":
        base = _parse_date(args["date"]) if args.get("date") else today
        res = base + dt.timedelta(days=int(args["days"]))
        return {"date": res.isoformat(), "weekday": res.strftime("%A")}
    if opn == "days_between":
        a = _parse_date(args["start"]) if args.get("start") else today
        b = _parse_date(args["end"])
        return {"days": (b - a).days}
    raise ValueError("op must be today | add_days | days_between")


# ---------------- http_api (open-meteo, keyless, pinned host) ----------------
def http_api(args: dict, ctx: ToolContext):
    place = args.get("place")
    lat, lon = args.get("latitude"), args.get("longitude")
    with httpx.Client(timeout=15) as c:
        if place and (lat is None or lon is None):
            g = c.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": place, "count": 1}).json()
            if not g.get("results"):
                return {"error": f"place {place!r} not found"}
            lat, lon = g["results"][0]["latitude"], g["results"][0]["longitude"]
        days = max(1, min(int(args.get("days", 3)), 7))
        r = c.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": lat, "longitude": lon, "forecast_days": days,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
            "timezone": "auto"}).json()
    return {"latitude": lat, "longitude": lon, "daily": r.get("daily", {})}


REGISTRY: dict[str, ToolSpec] = {
    "csv_lookup": ToolSpec(
        "csv_lookup", "Exact lookup of a code/value in the structured tables, or one read-only SELECT over the *_v views.",
        '{"code": "<exact identifier>"}  OR  {"sql": "SELECT ... FROM <table>_v WHERE ..."}', csv_lookup,
        private_data=True),
    "calculator": ToolSpec(
        "calculator", "Exact arithmetic for totals, discounts, percentages and unit conversions.",
        '{"expression": "12 * 44.00 * (1 - 0.03)"}', calculator),
    "current_date": ToolSpec(
        "current_date", "Today's date and date arithmetic (deadlines, validity, lead times, ETAs).",
        '{"op": "today"} | {"op": "add_days", "date": "YYYY-MM-DD", "days": 14} | {"op": "days_between", "start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}',
        current_date),
    "http_api": ToolSpec(
        "http_api", "Live weather forecast from the keyless open-meteo API.",
        '{"place": "Mumbai", "days": 3}', http_api, untrusted_content=True, external_send=True),
}


def run_tool(name: str, args: dict, ctx: ToolContext, allowed: set[str]) -> dict:
    if name not in allowed:
        return {"error": f"tool {name!r} is not attached to this agent"}
    try:
        return {"ok": True, "result": REGISTRY[name].run(args or {}, ctx)}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
