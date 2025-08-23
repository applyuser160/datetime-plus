from core import datetime


class TestCore:
    def test_strftime(self) -> None:
        result = datetime(2023, 5, 1).strftime("%Y/%m/%d %E%EN%EY年")
        assert result == "2023/05/01 R令和5年"

    def test_strptime(self) -> None:
        result = datetime.strptime("05/01 R令和5年", "%m/%d %E%EN%EY年")
        assert result == datetime(2023, 5, 1)
