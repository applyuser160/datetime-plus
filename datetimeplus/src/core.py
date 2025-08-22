import re
from datetime import date as base_date, datetime as base_datetime
from typing import Callable, override

# 和暦定義（start_date, era_name, short_name）
WAREKI_ERAS: dict[str, tuple[base_date, str]] = {
    "R": (base_date(2019, 5, 1), "令和"),
    "H": (base_date(1989, 1, 8), "平成"),
    "S": (base_date(1926, 12, 25), "昭和"),
    "T": (base_date(1912, 7, 30), "大正"),
    "M": (base_date(1868, 1, 25), "明治"),
}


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
