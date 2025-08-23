import re
from datetime import date as base_date, datetime as base_datetime
from typing import Any, Callable, Self, override

# 和暦定義（start_date, era_name, short_name）
WAREKI_ERAS: dict[str, tuple[base_date, str]] = {
    "R": (base_date(2019, 5, 1), "令和"),
    "H": (base_date(1989, 1, 8), "平成"),
    "S": (base_date(1926, 12, 25), "昭和"),
    "T": (base_date(1912, 7, 30), "大正"),
    "M": (base_date(1868, 1, 25), "明治"),
}


NAME_TO_START: dict[str, base_date] = {v[1]: v[0] for v in WAREKI_ERAS.values()}
ABBR_TO_START: dict[str, base_date] = {k: v[0] for k, v in WAREKI_ERAS.items()}


def to_wareki(date: base_date, format: str) -> str | None:
    """和暦フォーマット変換.

    Parameters
    ----------
    date : base_date
        変換対象の日付
    format : str
        フォーマット指定子

    Returns
    -------
    str | None
        変換された和暦文字列またはNone
    """
    for k, (start, _) in WAREKI_ERAS.items():
        if date >= start:
            match format:
                case "EN":
                    return WAREKI_ERAS[k][1]
                case "EY":
                    return str(date.year - start.year + 1)
                case "E":
                    return k
    return None


REPLACEMENTS: dict[str, Callable[[base_datetime], str]] = {
    "EN": lambda m: to_wareki(date=m.date(), format="EN") or "",
    "EY": lambda m: to_wareki(date=m.date(), format="EY") or "",
    "E": lambda m: to_wareki(date=m.date(), format="E") or "",
}


def to_halfwidth_digits(s: str) -> str:
    """
    全角数字→半角

    Parameters
    ----------
    s : str
        全角数字

    Returns
    -------
    str
        変換された半角文字列
    """
    table = {ord(f): ord("0") + i for i, f in enumerate("０１２３４５６７８９")}
    return s.translate(table)


def build_wareki_regex(fmt: str) -> tuple[re.Pattern[str], list[tuple[str, str]]]:
    """
    fmtを正規表現に変換

    Parameters
    ----------
    fmt : str
        フォーマット文字列

    Returns
    -------
    tuple[re.Pattern, list[tuple[str, str]]]
        正規表現 + [("EN","era_name1"), ("EY","era_year1"), ...] の対応リスト
    """
    pat = re.escape(fmt)
    tokens: list[tuple[str, str]] = []
    counter = {"EN": 0, "E": 0, "EY": 0}

    def repl_EN(_: Any) -> str:
        counter["EN"] += 1
        name = f"era_name{counter['EN']}"
        tokens.append(("EN", name))
        return f"(?P<{name}>" + "|".join(map(re.escape, NAME_TO_START)) + ")"

    def repl_E(_: Any) -> str:
        counter["E"] += 1
        name = f"era_abbr{counter['E']}"
        tokens.append(("E", name))
        return f"(?P<{name}>" + "|".join(map(re.escape, ABBR_TO_START)) + ")"

    def repl_EY(_: Any) -> str:
        counter["EY"] += 1
        name = f"era_year{counter['EY']}"
        tokens.append(("EY", name))
        return f"(?P<{name}>元|[0-9０-９]+)"

    pat = re.sub(r"%EN", repl_EN, pat)
    pat = re.sub(r"(?<!%)%E(?!Y)", repl_E, pat)  # %E だが %EY ではない
    pat = re.sub(r"%EY", repl_EY, pat)
    pat = re.sub(r"%[A-Za-z]", r".+?", pat)

    return re.compile("^" + pat + "$"), tokens


class datetime(base_datetime):
    """extended datetime class"""

    @override
    def strftime(self, format: str) -> str:
        """Strftime with wareki support.

        Parameters
        ----------
        format : str
            フォーマット文字列

        Returns
        -------
        str
            フォーマットされた日時文字列
        """
        masked_format = re.sub(
            pattern=r"%(EN|EY|E)",
            repl=lambda m: REPLACEMENTS[m.group(1)](self),
            string=format,
        )

        return super().strftime(masked_format)

    @override
    @classmethod
    def strptime(cls, date_string: str, format: str) -> Self:
        """Strptime with wareki support.

        Parameters
        ----------
        date_string : str
            パース対象の日時文字列
        format : str
            フォーマット文字列

        Returns
        -------
        Self
            パースされたdatetimeオブジェクト
        """
        has_name = "%EN" in format
        has_abbr = ("%E" in format) and ("%EY" not in format)
        has_year = "%EY" in format

        if has_year and (has_name or has_abbr):
            regex, tokens = build_wareki_regex(format)
            m = regex.match(date_string)
            if m:
                # era group と year group をペアで探す
                for i, (kind, gname) in enumerate(tokens):
                    if kind == "EN" or kind == "E":
                        if i + 1 < len(tokens) and tokens[i + 1][0] == "EY":
                            year_gname = tokens[i + 1][1]
                            era_txt = m.group(gname)
                            year_txt = m.group(year_gname)
                            era_year = (
                                1
                                if year_txt == "元"
                                else int(to_halfwidth_digits(year_txt))
                            )
                            if kind == "EN":
                                start_date = NAME_TO_START[era_txt]
                                start_idx, _ = m.span(gname)
                            else:
                                start_date = ABBR_TO_START[era_txt]
                                start_idx, _ = m.span(gname)
                            _, end_idx = m.span(year_gname)
                            gregorian = start_date.year + era_year - 1
                            # 部分置換
                            date_string = (
                                date_string[:start_idx]
                                + str(gregorian)
                                + date_string[end_idx:]
                            )
                            # fmt も置換
                            format = (
                                format.replace("%EN", "", 1)
                                .replace("%E", "", 1)
                                .replace("%EY", "%Y", 1)
                            )

        return super().strptime(date_string, format)
