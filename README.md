# literature-tracker

一个文献追踪 Skill。你给它一份参考文献清单，或者只说一个研究方向，它就能帮你把文献库建起来，之后持续追踪新论文，需要哪篇就讲哪篇，还能定期把新文献简报发到你邮箱。不限学科。

## 适合谁

- 要长期跟踪某个领域新进展的研究生和科研人员
- 不想写代码、不想部署服务器，希望说一句话就能用的人
- 想定期收到文献简报邮件的人

## 能用在哪

- **开题、进入新方向**：说出研究方向（比如"土壤碳汇""大模型对齐"），先建起第一版文献库
- **手头已有参考文献**：粘贴清单或 BibTeX，逐条核实后整理成结构化文献库
- **日常追新**：说一句"看看最近有什么新文献"，它去检索、归类、按相关度排序，去重后补进库里。除了关键词检索，还会查库里的核心文献最近被谁引用了——相关的新论文往往会引用你已有的文献
- **想读透某篇**：指定一篇，得到一页纸讲解：研究问题、方法、主要结果、局限，以及和你自己方向的关系
- **定期收简报**：配好邮箱后，新文献简报定期发到邮箱，开头有几句话概括这段时间的领域动态
- **写论文要用文献**：文献库可以直接导出 BibTeX，进论文或者同步到 Zotero、EndNote；反过来也能把手里的 .bib 导进来建库

## 你会得到什么

| 你做的 | 得到的 |
|---|---|
| 提供研究方向或参考文献 | 一份文献清单 `reading_list.jsonl`，每条的标题、作者、期刊、日期、DOI、摘要齐全，附主题分布 |
| 说"更新文献" | 上次更新之后的新论文，归好类、按相关度排好序，合并进清单 |
| 说"讲讲这篇" | 一页纸的精读笔记 |
| 说"发本周简报到邮箱" | 一封 HTML 简报邮件：开头几句话概括本期动态，每篇附两三句导读 |
| 说"导出 BibTeX" | `refs.bib`，可以直接用 |

## 上手

1. 首次使用约两分钟：告诉它研究方向，或者粘贴参考文献（要收邮件的话再提供邮箱和 SMTP 授权码）
2. 看它整理出的第一版清单，确认是否符合预期
3. 之后就是一句话的事：更新、精读、推送
4. 想全自动的话，配一次 launchd 或 cron，简报会定期自己发到邮箱

## 安装

```bash
git clone https://github.com/nonolwang/literature-tracker.git
cp -R literature-tracker/literature-tracker ~/.bohrium/skills/literature-tracker
```

新开一个对话，说"帮我搭建 XX 方向的文献追踪"就会触发，第一次用会带你完成初始化。

## 几个值得说的点

- **不挑学科**：关键词、主题词表、追踪来源都按你的方向现场生成
- **不用装依赖**：脚本只用 Python 标准库，检索走 OpenAlex、arXiv 这些免费接口，不需要付费 key
- **数据在你自己手里**：文献清单就是项目目录下的纯文本文件，可以直接看、直接改，也能用 git 管
- **授权码不落盘**：邮箱的 SMTP 授权码（注意不是登录密码）只走环境变量，不写进任何文件
- **文献不是编的**：清单里每条都来自检索接口的实际返回，不是模型凭记忆生成的

## 目录结构

```
literature-tracker/
├── SKILL.md                          # 技能主说明：能力、上手流程、各工作模式
├── scripts/
│   ├── fetch_papers.py               # 抓取：OpenAlex / arXiv / 期刊 RSS / 引用追踪
│   ├── classify_papers.py            # 主题分类，可按相关度打分排序
│   ├── send_digest.py                # 邮件简报推送，支持预览和导出 HTML
│   └── export_bibtex.py              # 文献库和 BibTeX 互转
├── assets/
│   ├── tracker_config.template.json  # 配置模板
│   └── examples/                     # 词表和期刊源的示例
├── references/
│   ├── push-setup.md                 # 邮箱 SMTP 和定时推送的配置方法
│   └── paper-explainer.md            # 精读笔记的模板
```

## 也可以直接用脚本

```bash
# 抓取近 7 天文献（关键词换成你的方向）
python3 literature-tracker/scripts/fetch_papers.py \
    --config tracker_config.json --state tracker_state.json --output new.jsonl

# 按你的主题词表分类
python3 literature-tracker/scripts/classify_papers.py \
    --input new.jsonl --topics topics.json --require-match --output classified.jsonl

# 预览并发送邮件简报
python3 literature-tracker/scripts/send_digest.py \
    --config tracker_config.json --input classified.jsonl --subject "文献简报" --dry-run
```

## 已知限制

- 有些出版商的 RSS 源会失效或者反爬，脚本会跳过并记日志，主要靠 OpenAlex 和 arXiv
- 中文文献（知网、万方）没有公开 API，需要通过检索补充或者手动录入
- OpenAlex 在共享 IP 上偶尔限流，脚本会自动重试，配置邮箱 `mailto` 会好一些

## 致谢

本技能基于作者使用玻尔等智能体自建的农经部分领域文献追踪网站（https://stardyvalley.dpdns.org/# ）的工作流提炼、泛化而成，设计与开发在**玻尔（Bohrium）科研平台**的 SciMaster 智能体辅助下完成。感谢玻尔平台提供的智能体开发与技能运行环境。

## 原创声明

本项目为 **100% 原创**作品：全部代码、技能说明与文档均由项目作者（在玻尔 SciMaster 智能体辅助下）原创完成，未复制任何第三方项目的代码或文档。本项目以 [MIT License](LICENSE) 开源。
