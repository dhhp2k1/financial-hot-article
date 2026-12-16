# financial-hot-article · 财经热点写作

一套中文财经公众号写作 Skill，配有可独立运行的 Python 命令行工具。适合从 A 股盘中异动、收盘行情或海外市场新闻中筛选选题，保留事实出处，再检查成稿。

[写作规则](SKILL.md) · [A 股多热点](references/mode-multi.md) · [海外与休市复盘](references/mode-global.md) · [更新记录](CHANGELOG.md)

## 独立安装

准备 Git 和 Python 3.10+。在空闲的父目录执行以下命令，保留独立的 Git 仓库，方便后续更新。

```sh
git clone --branch main https://github.com/dhhp2k1/financial-hot-article.git
cd financial-hot-article
python scripts/mkt.py -h
python scripts/check_offline.py
```

如果系统使用 python3，请相应替换命令。要作为 Skill 使用，可直接在支持 SKILL.md 的客户端技能目录下克隆，再按客户端说明重新加载。也可只下载 [v7.8 源码](https://github.com/dhhp2k1/financial-hot-article/releases/tag/v7.8) 解压使用，压缩包安装不支持 Git 更新。

核心命令和离线测试只需标准库。宏观日历需要 akshare，海外行情可用 yfinance 增强。任选以下方式安装 [可选依赖](requirements.txt)，脚本会创建项目内的 .venv。之后用对应的虚拟环境解释器替换示例中的 python。

| 平台 | 安装 | 解释器 |
| --- | --- | --- |
| Windows PowerShell | `.\setup.bat` | `.\.venv\Scripts\python.exe` |
| macOS / Linux | `bash setup.sh` | `.venv/bin/python` |

## 从行情到稿件

在仓库根目录依次运行。行情和新闻请求需要联网。

```sh
python scripts/mkt.py now
python scripts/mkt.py scan
python scripts/mkt.py news cls --hours 8
python scripts/mkt.py ledger init
```

1. 先核对北京时间、交易日和行情日期。查看高成交个股、盘中触板回落和午后快讯，选出值得追踪的事件。休市时可用 `python scripts/mkt.py global` 查看海外市场。
2. 在默认输出目录 `fha-runs/日期/` 的 ledger.md 中记录核实过的数据、口径、时间和原文链接。区分盘中与收盘、预期与已公布值。检查数据源返回的覆盖范围和旧数据提示。
3. 由作者或写作助手根据底稿起草、改写并保存两版稿件。以下示例假设三个文件位于当前目录，实际使用时替换为对应路径。

```sh
python scripts/mkt.py lint final.md --ledger ledger.md --before draft.md
```

有收评数据时可追加 `--recap recap.json`。如另行使用 xueqiu-scraper 获取了原始帖子，可运行 `python scripts/mkt.py xqcheck xueqiu.md --src raw`，将 raw 换成原始输出目录。缺少原始材料时跳过该附录。请将稿件、底稿和采集结果保存在私有目录，避免提交到公开仓库。

## 测试与边界

- `python scripts/check_offline.py` 运行 unittest 离线回归，覆盖命令入口、文档引用、行情处理、稿件检查、附录核对和更新逻辑。推送到 main 或向 main 提交 PR 时，GitHub Actions 会在 Python 3.10 和 3.14 上运行同一入口。
- `python scripts/mkt.py selftest` 联网检查数据源。接口限流、字段变化或网络故障都可能影响结果。离线通过无法保证实时行情可用。
- 自动检查只能发现部分格式、数字和引用问题。发布前仍需核对原始公告、事实和因果关系。示例仅用于演示工具用法。

## 更新与回退

先备份私有文件，确认工作区干净，记下更新前的完整提交号。

```sh
git status -sb
git rev-parse HEAD
python scripts/update.py
git rev-parse HEAD
python scripts/check_offline.py
```

更新器只对官方 origin 的独立、干净 main 执行快进，跟随最新 main。跳过或失败时也可能返回零，请检查输出和实际提交号。固定版本可用 `git fetch origin tag v7.8` 后执行 `git switch --detach v7.8`。

需要回退时，确认没有未保存的修改或私有文件冲突，将 `git switch --detach OLD_SHA` 中的 OLD_SHA 换成此前记录的提交号。重新运行离线检查，旧版缺少入口时可用 `python -X utf8 -m unittest discover`。分离状态会跳过更新，执行 `git switch main` 可返回主分支。
