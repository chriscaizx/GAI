"""Pure parsers for ChinaBond yield tables and NBS CPI release text."""
import re
from datetime import date, datetime
from io import StringIO
from math import isfinite

import pandas as pd

_CGB_NAMES = {"中债国债收益率曲线", "财政部-中国国债收益率曲线"}
_TENORS = {
    "0": "0", "0年": "0", "隔夜": "0", "即期": "0",
    "1月": "1M", "1个月": "1M", "2月": "2M", "2个月": "2M",
    "3月": "3M", "3个月": "3M", "6月": "6M", "6个月": "6M",
    "9月": "9M", "9个月": "9M", "1年": "1Y", "2年": "2Y",
    "3年": "3Y", "4年": "4Y", "5年": "5Y", "6年": "6Y",
    "7年": "7Y", "8年": "8Y", "9年": "9Y", "10年": "10Y",
    "15年": "15Y", "20年": "20Y", "30年": "30Y", "40年": "40Y",
    "50年": "50Y",
}


def _as_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raise ValueError("asof must be a date")


def _cell_date(value):
    text = str(value).strip()
    match = re.fullmatch(r"(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})日?", text)
    if not match:
        return None
    try:
        return date(*map(int, match.groups()))
    except ValueError:
        return None


def _number(value):
    text = str(value).strip().replace(",", "").replace("％", "%")
    if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)%?", text):
        return None
    try:
        result = float(text.rstrip("%"))
    except ValueError:
        return None
    return result if isfinite(result) else None


def parse_cgb_table(html, asof):
    """Return observed (date, tenor, percent) rows from the named CGB table."""
    target = _as_date(asof)
    if target > date.today():
        raise ValueError("future asof")
    if not isinstance(html, str) or not html.strip():
        return []
    try:
        tables = pd.read_html(StringIO(html))
    except (ValueError, ImportError):
        return []
    answer, seen = [], set()
    for frame in tables:
        frame = frame.dropna(how="all").dropna(axis=1, how="all")
        if frame.empty:
            continue
        flattened = [str(x).strip() for x in frame.columns]
        column_day = _cell_date(flattened[0].split("(")[0].strip().split("（")[0].strip())
        for _, row in frame.iterrows():
            values = list(row)
            if str(values[0]).strip() not in _CGB_NAMES:
                continue
            observed = column_day
            if observed != target:
                continue
            for column, value in zip(flattened, values):
                tenor = _TENORS.get(column.replace(" ", ""))
                if tenor is None:
                    continue
                percent = _number(value)
                if percent is None or not 0 <= percent <= 100:
                    raise ValueError("malformed yield")
                key = (observed, tenor)
                if key in seen:
                    raise ValueError("duplicate observation")
                seen.add(key)
                answer.append((observed, tenor, percent))
    return answer


def parse_nbs_cpi(text):
    """Return (year, month, annual_yoy_percent), or None when not unambiguous."""
    if not isinstance(text, str) or not text.strip():
        return None
    if re.search(r"核心|不包括食品和能源|城市|农村|城镇|乡村", text):
        return None
    months = re.findall(r"(?:(\d{4})\s*年\s*)?(\d{1,2})\s*月份?", text)
    stamps = {(year, int(month)) for year, month in months if 1 <= int(month) <= 12}
    years = set(re.findall(r"(?<!\d)(\d{4})\s*年", text))
    if len(stamps) != 1 or len(years) > 1:
        return None
    explicit_year, month = next(iter(stamps))
    if not explicit_year:
        if len(years) != 1:
            return None
        explicit_year = next(iter(years))
    elif years and years != {explicit_year}:
        return None
    pattern = (r"居民消费价格(?:\s*总水平)?(?:\s*指数)?\s*"
               r"(?:同比|与上年同月相比|比上年同月)\s*"
               r"(上涨|上升|下降|降低|持平)\s*"
               r"(\d+(?:\.\d+)?)\s*[%％]")
    matches = re.findall(pattern, text)
    if len(matches) != 1:
        return None
    direction, magnitude = matches[0]
    if direction == "持平" and float(magnitude) != 0:
        return None
    value = float(magnitude)
    if direction in {"下降", "降低"}:
        value = -value
    return int(explicit_year), month, value
