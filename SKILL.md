---
name: financial-hot-article
version: "7.7.1"
description: "财经公众号热点写作：四步流程与领域判断入口。"
---

# 财经公众号热点写作

1. **流程与选题**：`now` / `scan` 出列表 → 人工选题按需加载模式文档（A股多热点读 `references/mode-multi.md`；休市/海外/地缘复盘读 `references/mode-global.md`）→ `ledger.md` 隔离深挖 → `draft.md` 改写为 `final.md` 并过 `python scripts/mkt.py lint final.md --ledger ledger.md --before draft.md [--recap recap.json]` 与 `xqcheck`。选题优先按高成交人气龙头异动（`active_movers` 领涨/领跌大票）与高辨识度主线板块排序，降权无大票共振的小微游资概念与纯宏观凑数题。
2. **口径与时间**：严分事件时间、发布时间、交易日；`basis` 为旧数据不得写入；`未公布`宏观数据只写市场预期；ETF 替代指数不得写成原指数。
3. **归因与底线**：观点/预测/独家测算必须正文点名机构或媒体；客观行情只留底稿不加媒体前缀；热赛道必搜反方且分歧宁缺毋滥；不采信无链接传闻或旧研报；雪球讨论仅入 `xueqiu.md` 附录。查无突发公告改写为“截至发稿尚未发布相关公告”，禁写“未检索到/近7天多家机构研报”等工具腔。
