# shopping-aggregator

<!-- generated:languages -->
[English](README.md) | **简体中文**
<!-- /generated:languages -->

按结账时真正要付的钱来比较购物方案。每个价格都现场读取、标明时间、核验过，只有你明确说了才下单。

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v2.0.1](https://img.shields.io/badge/Version-v2.0.1-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v1](https://img.shields.io/badge/Config%20Schema-v1-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

## 它是什么

shopping-aggregator 是一个 Claude Code skill，帮你做买东西时的决定：去哪里买、这个价算不算便宜、要不要等促销，以及哪张机票、哪家酒店的总价才是真的最低。它把购物需求分派到[来源索引](skills/shopping-aggregator/reference/sources-index.md)里的各个购物方向（美国零售、淘宝和京东、跨境、优惠码与浏览器插件、机票酒店等），实时读取和历史价格交给宿主上已有的工具（Playwright、BigGo、Keepa 等），自己只做购物这一层：对准具体的型号和规格，按核验过的优惠叠加后的到手价排序，给卖家和证据分级，在购物车里实测优惠码，再把所有没查到的渠道逐个列出来。

每位买家的市场、会员和下单权限都放在一个私有（PRIVATE）伴生仓里，所以同一个 skill 可以替好几个人买东西，各人的配置和账本不会混。完整流程和质量护栏写在 [SKILL.md](skills/shopping-aggregator/SKILL.md)；每一项设置、默认值和设置方法见 [CONFIG.md](CONFIG.md)，由 [config.schema.json](config.schema.json) 生成。

它不做这些事：

- 卖家视角的工具或市场调研。选品调研、FBA 和批发货源、SEO、社交舆情归 [market-intel](https://github.com/DaizeDong/market-intel) 管。
- 购物引擎、MCP 服务或降价提醒服务。它只调度现有的来源，一次跑一轮比价；要长期盯价，它会推荐一个现成的追踪工具。
- 无人值守的代购。它从不替你登录，没有逐次的明确指示就不下单，不替你兑现返利；机票和酒店在预订之前就交还给你。

## 安装

<!-- generated:install -->
```text
/plugin install github:DaizeDong/shopping-aggregator
```
<!-- /generated:install -->

skill 的脚本需要 `jsonschema>=4.17`，以及本机 fleet-guards 检出里的 `fleet_guards` 包。先给伴生仓建一个空的私有仓库并克隆下来，然后运行：

```bash
pip install "jsonschema>=4.17"
pip install -e "$(git config --get fleet.guards)"
python skills/shopping-aggregator/scripts/config_cli.py init --config-dir <clone>
python skills/shopping-aggregator/scripts/config_cli.py doctor --config-dir <clone>  # 列出每一项要填的值
python skills/shopping-aggregator/scripts/verify_config.py --config-dir <clone>   # 配置填好后显示 READY
```

没有伴生仓也能比价，缺什么买家信息会直接问你，只是它自己永远不会提交订单。伴生仓的目录结构在 [storage.contract.json](storage.contract.json) 里声明。

## 局限

- 结果取决于宿主上接了哪些来源。缺了某个来源，报告里会写明覆盖缺口，不会靠猜补上。
- 工具笔记和数据表都是带日期的线索。每次运行都会重新核验它用到的价格、条款和关税规则，所以笔记过时不一定让结论出错，但会让这一轮多读几次。
- 需要登录的渠道要你在运行中亲自登录；你拒绝登录或者人不在，都会作为一类明确的缺口报告出来。
- 只做零售购买，而且只在所选买家配置允许代理结账的零售商那里下单。

## 文档

<!-- generated:docs -->
- [CONFIG.md](CONFIG.md)（英文）
- [PHILOSOPHY.md](PHILOSOPHY.md)（英文）
- [ROADMAP.md](ROADMAP.md)（英文）
<!-- /generated:docs -->

## 致谢与引用

本仓库用 [skill-smith](https://github.com/DaizeDong/skill-smith)（MIT）构建，shopping-aggregator 使用自己的 [LICENSE](LICENSE)。引用 shopping-aggregator 请用 [CITATION.cff](CITATION.cff)（GitHub 上的 "Cite this repository"）。

## 许可

MIT，见 [LICENSE](LICENSE)。
