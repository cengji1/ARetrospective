"""
文件说明：板块别名归一化服务。
作用：承接核心业务计算、缓存读写和数据聚合，是路由与采集/数据库之间的逻辑层。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

from dataclasses import dataclass  # 导入依赖模块或业务对象，供后续代码使用。
import re  # 导入依赖模块或业务对象，供后续代码使用。


@dataclass(frozen=True) # 给下面的函数或类添加框架约定的额外能力。
class CanonicalBoardLabel:  # 定义 CanonicalBoardLabel 类，用来描述数据模型、配置或业务对象。
    key: str # 执行当前语句，完成该位置对应的数据处理或流程控制。
    label: str # 执行当前语句，完成该位置对应的数据处理或流程控制。


_EXACT_RULES: dict[str, CanonicalBoardLabel] = { # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "\u516c\u544a": CanonicalBoardLabel("announcement", "\u516c\u544a"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u5176\u4ed6": CanonicalBoardLabel("other", "\u5176\u4ed6"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "ST\u677f\u5757": CanonicalBoardLabel("st_board", "ST\u677f\u5757"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u5316\u5de5": CanonicalBoardLabel("chemical", "\u5316\u5de5"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u98ce\u7535": CanonicalBoardLabel("wind_power", "\u98ce\u7535"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u50a8\u80fd": CanonicalBoardLabel("pv_storage", "\u5149\u4f0f\u50a8\u80fd"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u65b0\u80fd\u6e90\u4ea7\u4e1a\u94fe": CanonicalBoardLabel("pv_storage", "\u5149\u4f0f\u50a8\u80fd"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u5149\u4f0f": CanonicalBoardLabel("pv_storage", "\u5149\u4f0f\u50a8\u80fd"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u5149\u4f0f\u50a8\u80fd": CanonicalBoardLabel("pv_storage", "\u5149\u4f0f\u50a8\u80fd"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u667a\u80fd\u7535\u7f51": CanonicalBoardLabel("power_grid", "\u7535\u529b/\u7b97\u7535\u534f\u540c"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u7535\u529b": CanonicalBoardLabel("power_grid", "\u7535\u529b/\u7b97\u7535\u534f\u540c"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u667a\u80fd\u7535\u8868": CanonicalBoardLabel("power_grid", "\u7535\u529b/\u7b97\u7535\u534f\u540c"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u7279\u9ad8\u538b": CanonicalBoardLabel("power_grid", "\u7535\u529b/\u7b97\u7535\u534f\u540c"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u865a\u62df\u7535\u5382": CanonicalBoardLabel("power_grid", "\u7535\u529b/\u7b97\u7535\u534f\u540c"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u7b97\u529b": CanonicalBoardLabel("ai_compute", "AI\u7b97\u529b"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u6db2\u51b7": CanonicalBoardLabel("ai_compute", "AI\u7b97\u529b"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u6570\u636e\u4e2d\u5fc3": CanonicalBoardLabel("ai_compute", "AI\u7b97\u529b"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "AI\u7b97\u529b": CanonicalBoardLabel("ai_compute", "AI\u7b97\u529b"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u5149\u901a\u4fe1": CanonicalBoardLabel("optical_comm", "\u5149\u901a\u4fe1"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u53ef\u63a7\u6838\u805a\u53d8": CanonicalBoardLabel("nuclear_fusion", "\u53ef\u63a7\u6838\u805a\u53d8"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u7164\u70ad": CanonicalBoardLabel("coal", "\u7164\u70ad"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u5546\u4e1a\u822a\u5929": CanonicalBoardLabel("aerospace_low_altitude", "\u822a\u5929/\u4f4e\u7a7a"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u4f4e\u7a7a\u7ecf\u6d4e": CanonicalBoardLabel("aerospace_low_altitude", "\u822a\u5929/\u4f4e\u7a7a"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u822a\u5929": CanonicalBoardLabel("aerospace_low_altitude", "\u822a\u5929/\u4f4e\u7a7a"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u822a\u5929\u519b\u5de5": CanonicalBoardLabel("aerospace_low_altitude", "\u822a\u5929/\u4f4e\u7a7a"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u6709\u8272\u91d1\u5c5e": CanonicalBoardLabel("nonferrous_metals", "\u6709\u8272\u91d1\u5c5e"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u9ec4\u91d1\u767d\u94f6": CanonicalBoardLabel("precious_metals", "\u9ec4\u91d1\u767d\u94f6"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u767d\u9152": CanonicalBoardLabel("baijiu", "\u767d\u9152"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u6d88\u8d39": CanonicalBoardLabel("consumer_retail", "\u6d88\u8d39\u96f6\u552e"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u6d88\u8d39\u96f6\u552e": CanonicalBoardLabel("consumer_retail", "\u6d88\u8d39\u96f6\u552e"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u4e2d\u56fd\u8d44\u4ea7": CanonicalBoardLabel("china_assets", "\u4e2d\u56fd\u8d44\u4ea7"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u533b\u7597\u533b\u836f": CanonicalBoardLabel("pharma", "\u533b\u836f"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u533b\u836f": CanonicalBoardLabel("pharma", "\u533b\u836f"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u533b\u836f\u751f\u7269": CanonicalBoardLabel("pharma", "\u533b\u836f"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u751f\u7269\u533b\u836f": CanonicalBoardLabel("pharma", "\u533b\u836f"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u533b\u7597\u5668\u68b0": CanonicalBoardLabel("pharma", "\u533b\u836f"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u5316\u5b66\u5236\u836f": CanonicalBoardLabel("pharma", "\u533b\u836f"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u5316\u5b66\u539f\u6599\u836f": CanonicalBoardLabel("pharma", "\u533b\u836f"), # 调用这行代码对应的处理能力，推进当前业务流程。
    "\u521b\u65b0\u836f": CanonicalBoardLabel("pharma", "\u533b\u836f"), # 调用这行代码对应的处理能力，推进当前业务流程。
}

_KEYWORD_RULES: list[tuple[CanonicalBoardLabel, tuple[str, ...]]] = [ # 执行当前语句，完成该位置对应的数据处理或流程控制。
    (
        CanonicalBoardLabel("power_grid", "\u7535\u529b/\u7b97\u7535\u534f\u540c"), # 调用这行代码对应的处理能力，推进当前业务流程。
        ("\u667a\u80fd\u7535\u7f51", "\u7279\u9ad8\u538b", "\u865a\u62df\u7535\u5382", "\u7535\u7f51", "\u7535\u529b", "\u7b97\u7535\u534f\u540c"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    (
        CanonicalBoardLabel("pv_storage", "\u5149\u4f0f\u50a8\u80fd"), # 调用这行代码对应的处理能力，推进当前业务流程。
        ("\u50a8\u80fd", "\u5149\u4f0f", "\u65b0\u80fd\u6e90\u4ea7\u4e1a\u94fe", "\u9006\u53d8\u5668", "\u9502\u7535"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    (
        CanonicalBoardLabel("ai_compute", "AI\u7b97\u529b"), # 调用这行代码对应的处理能力，推进当前业务流程。
        ("\u7b97\u529b", "\u6db2\u51b7", "\u670d\u52a1\u5668", "\u6570\u636e\u4e2d\u5fc3", "\u667a\u7b97"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    (
        CanonicalBoardLabel("optical_comm", "\u5149\u901a\u4fe1"), # 调用这行代码对应的处理能力，推进当前业务流程。
        ("\u5149\u901a\u4fe1", "\u5149\u6a21\u5757", "CPO", "\u94dc\u7f06", "F5G"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    (
        CanonicalBoardLabel("aerospace_low_altitude", "\u822a\u5929/\u4f4e\u7a7a"), # 调用这行代码对应的处理能力，推进当前业务流程。
        ("\u5546\u4e1a\u822a\u5929", "\u4f4e\u7a7a", "\u536b\u661f", "\u706b\u7bad", "\u822a\u7a7a\u822a\u5929"), # 执行当前语句，完成该位置对应的数据处理或流程控制。
    ),
    (
        CanonicalBoardLabel("pharma", "\u533b\u836f"), # 调用这行代码对应的处理能力，推进当前业务流程。
        (
            "\u533b\u836f", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "\u533b\u7597", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "\u521b\u65b0\u836f", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "\u51cf\u80a5\u836f", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "\u751f\u7269\u533b\u836f", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "\u533b\u7597\u5668\u68b0", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "CXO", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "CRO", # 执行当前语句，完成该位置对应的数据处理或流程控制。
            "GLP-1", # 执行当前语句，完成该位置对应的数据处理或流程控制。
        ),
    ),
]

_SAFE_KEY_PATTERN = re.compile(r"[^0-9A-Za-z\u4e00-\u9fff]+") # 设置 _SAFE_KEY_PATTERN，保存后续处理需要使用的值。


def _emerging_key(label: str) -> str:  # 定义 _emerging_key 函数，把这段可复用处理逻辑集中封装。
    cleaned = _SAFE_KEY_PATTERN.sub("_", str(label or "").strip()).strip("_") # 设置 cleaned，保存后续处理需要使用的值。
    return f"raw::{cleaned or 'unknown'}"  # 返回当前函数的处理结果或页面要渲染的结构。


def canonicalize_board_label(name: str, reason: str = "") -> CanonicalBoardLabel:  # 定义 canonicalize_board_label 函数，把这段可复用处理逻辑集中封装。
    text = str(name or "").strip() # 设置 text，保存后续处理需要使用的值。
    if not text:  # 判断 not text，决定是否进入这个处理分支。
        return CanonicalBoardLabel("other", "\u5176\u4ed6")  # 返回当前函数的处理结果或页面要渲染的结构。

    exact = _EXACT_RULES.get(text) # 设置 exact，保存后续处理需要使用的值。
    if exact is not None:  # 判断 exact is not None，决定是否进入这个处理分支。
        return exact  # 返回当前函数的处理结果或页面要渲染的结构。

    haystack = f"{text}\n{reason or ''}" # 设置 haystack，保存后续处理需要使用的值。
    for candidate, keywords in _KEYWORD_RULES:  # 遍历数据集合，逐项执行同一套处理逻辑。
        if any(keyword in haystack for keyword in keywords):  # 判断 any(keyword in haystack for keyword in keywords)，决定是否进入这个处理分支。
            return candidate  # 返回当前函数的处理结果或页面要渲染的结构。

    return CanonicalBoardLabel(_emerging_key(text), text)  # 返回当前函数的处理结果或页面要渲染的结构。
