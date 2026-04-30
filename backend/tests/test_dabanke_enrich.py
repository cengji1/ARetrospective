"""
文件说明：test_dabanke_enrich 自动化测试。
作用：验证对应接口、服务或工具函数的行为，防止后端改动破坏既有业务逻辑。
"""

from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
import unittest  # 导入依赖模块或业务对象，供后续代码使用。

sys.path.insert(0, str(Path(__file__).resolve().parent)) # 调用这行代码对应的处理能力，推进当前业务流程。

from _bootstrap import configure_test_env  # 导入依赖模块或业务对象，供后续代码使用。

configure_test_env() # 调用这行代码对应的处理能力，推进当前业务流程。

from app.collectors.dabanke import (  # noqa: E402
    _extract_latest_quote_date_from_hangqing_html, # 执行当前语句，完成该位置对应的数据处理或流程控制。
    _parse_stock_page, # 执行当前语句，完成该位置对应的数据处理或流程控制。
)
from app.collectors.fried import _get_max_limit_pct  # noqa: E402


SAMPLE_HTML = """ # 设置 SAMPLE_HTML，保存后续处理需要使用的值。
<!DOCTYPE html> # 执行当前语句，完成该位置对应的数据处理或流程控制。
<html lang="zh-CN"> # 执行当前语句，完成该位置对应的数据处理或流程控制。
  <body> # 执行当前语句，完成该位置对应的数据处理或流程控制。
    <p>股票TS码: 000892.SZ 板块:文化传媒-影视动漫-影视 <a href="/hangqing-000892.html">历史行情数据</a></p> # 执行当前语句，完成该位置对应的数据处理或流程控制。
    <div> # 执行当前语句，完成该位置对应的数据处理或流程控制。
      <img src="https://webquoteklinepic.eastmoney.com/GetPic.aspx?id=0008922&imageType=KXL" /> # 执行当前语句，完成该位置对应的数据处理或流程控制。
      <img src="https://webquotepic.eastmoney.com/GetPic.aspx?id=0008922&imageType=r" /> # 执行当前语句，完成该位置对应的数据处理或流程控制。
    </div> # 执行当前语句，完成该位置对应的数据处理或流程控制。
    <table> # 执行当前语句，完成该位置对应的数据处理或流程控制。
      <thead> # 执行当前语句，完成该位置对应的数据处理或流程控制。
        <tr><th>日期</th><th>时间</th><th>事件</th><th>原因</th></tr> # 执行当前语句，完成该位置对应的数据处理或流程控制。
      </thead> # 执行当前语句，完成该位置对应的数据处理或流程控制。
      <tbody> # 执行当前语句，完成该位置对应的数据处理或流程控制。
        <tr><td>2026-02-10</td><td>09:25:00</td><td>涨停</td><td>影视院线+AIGC 公司发布新模型</td></tr> # 执行当前语句，完成该位置对应的数据处理或流程控制。
        <tr><td>2026-02-09</td><td>10:02:01</td><td>曾涨停</td><td>历史原因</td></tr> # 执行当前语句，完成该位置对应的数据处理或流程控制。
      </tbody> # 执行当前语句，完成该位置对应的数据处理或流程控制。
    </table> # 执行当前语句，完成该位置对应的数据处理或流程控制。
  </body> # 执行当前语句，完成该位置对应的数据处理或流程控制。
</html> # 执行当前语句，完成该位置对应的数据处理或流程控制。
"""

SAMPLE_HANGQING_HTML = """ # 设置 SAMPLE_HANGQING_HTML，保存后续处理需要使用的值。
<table> # 执行当前语句，完成该位置对应的数据处理或流程控制。
  <thead> # 执行当前语句，完成该位置对应的数据处理或流程控制。
    <tr><th>日期</th><th>开盘</th><th>收盘</th></tr> # 执行当前语句，完成该位置对应的数据处理或流程控制。
  </thead> # 执行当前语句，完成该位置对应的数据处理或流程控制。
  <tbody> # 执行当前语句，完成该位置对应的数据处理或流程控制。
    <tr><td>2026-02-10</td><td>8.05</td><td>8.15</td></tr> # 执行当前语句，完成该位置对应的数据处理或流程控制。
  </tbody> # 执行当前语句，完成该位置对应的数据处理或流程控制。
</table> # 执行当前语句，完成该位置对应的数据处理或流程控制。
"""


class DabankeParserTests(unittest.TestCase): # 定义 DabankeParserTests 类，用来承载本模块的数据结构或业务能力。
    def test_parse_stock_page_extracts_chart_reason_and_sector(self): # 定义 test_parse_stock_page_extracts_chart_reason_and_sector 函数，把这段处理逻辑封装成可复用入口。
        info = _parse_stock_page( # 设置 info，保存后续处理需要使用的值。
            code="000892", # 设置 code，保存后续处理需要使用的值。
            date="2026-02-10", # 设置 date，保存后续处理需要使用的值。
            source_url="https://dabanke.com/gupiao-000892.html", # 设置 source_url，保存后续处理需要使用的值。
            html=SAMPLE_HTML, # 设置 html，保存后续处理需要使用的值。
        )
        self.assertEqual(info.code, "000892") # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(info.event, "涨停") # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(info.first_time, "09:25") # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(info.chart_trade_date, "2026-02-10") # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertIn("影视动漫", info.sector_tags) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertTrue(info.reason.startswith("影视院线+AIGC")) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertIn("daily", info.chart_urls) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertIn("min", info.chart_urls) # 调用这行代码对应的处理能力，推进当前业务流程。

    def test_parse_stock_page_falls_back_when_date_missing(self): # 定义 test_parse_stock_page_falls_back_when_date_missing 函数，把这段处理逻辑封装成可复用入口。
        info = _parse_stock_page( # 设置 info，保存后续处理需要使用的值。
            code="000892", # 设置 code，保存后续处理需要使用的值。
            date="2026-02-11", # 设置 date，保存后续处理需要使用的值。
            source_url="https://dabanke.com/gupiao-000892.html", # 设置 source_url，保存后续处理需要使用的值。
            html=SAMPLE_HTML, # 设置 html，保存后续处理需要使用的值。
        )
        # date 不命中时，优先回退到最近的“涨停”事件
        self.assertEqual(info.event, "涨停") # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(info.first_time, "09:25") # 调用这行代码对应的处理能力，推进当前业务流程。

    def test_extract_latest_quote_date_from_hangqing_html(self): # 定义 test_extract_latest_quote_date_from_hangqing_html 函数，把这段处理逻辑封装成可复用入口。
        latest = _extract_latest_quote_date_from_hangqing_html(SAMPLE_HANGQING_HTML) # 设置 latest，保存后续处理需要使用的值。
        self.assertEqual(latest, "2026-02-10") # 调用这行代码对应的处理能力，推进当前业务流程。


class FriedLimitPctTests(unittest.TestCase): # 定义 FriedLimitPctTests 类，用来承载本模块的数据结构或业务能力。
    def test_get_max_limit_pct_by_market(self): # 定义 test_get_max_limit_pct_by_market 函数，把这段处理逻辑封装成可复用入口。
        self.assertEqual(_get_max_limit_pct("920167"), 30.0) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(_get_max_limit_pct("831010"), 30.0) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(_get_max_limit_pct("301231"), 20.0) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(_get_max_limit_pct("688025"), 20.0) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.assertEqual(_get_max_limit_pct("600352"), 10.0) # 调用这行代码对应的处理能力，推进当前业务流程。


if __name__ == "__main__": # 判断条件是否成立，从而选择要执行的分支逻辑。
    unittest.main() # 调用这行代码对应的处理能力，推进当前业务流程。
