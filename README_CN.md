# shopping-aggregator

<!-- generated:languages -->
[English](README.md) | **简体中文**
<!-- /generated:languages -->

这是一个给 Claude Code 用的购物比价技能，帮你找出查到的商家里，哪家的到手价最低。

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v3.1.0](https://img.shields.io/badge/Version-v3.1.0-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v3](https://img.shields.io/badge/Config%20Schema-v3-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

想买某个型号，或拿不准要不要等降价，都可以直接问。它逐店核对型号和规格，算上运费、税费和关税，只扣购物车里实际生效的优惠。结果按到手价排序，注明查询时间、库存和卖家。之后才到账的返利单列，暂时算不准的费用和没查到的商家也会标出来。如果你在犹豫要不要等，它还会查历史价。

每位买家的市场、会员和下单权限都放在一个私有（PRIVATE）伴生仓里，所以同一个 skill 可以替好几个人买东西，各人的配置和账本不会混。完整流程和质量护栏写在 [SKILL.md](skills/shopping-aggregator/SKILL.md)；每一项设置、默认值和设置方法见 [CONFIG.md](CONFIG.md)，由 [config.schema.json](config.schema.json) 生成。

它不做这些事：

- 卖家视角的工具或市场调研。选品调研、FBA 和批发货源、SEO、社交舆情归 [market-intel](https://github.com/DaizeDong/market-intel) 管。
- 购物引擎、MCP 服务或降价提醒服务。它只调度现有的来源，一次跑一轮比价；要长期盯价，它会推荐一个现成的追踪工具。
- 无人值守的代购。它从不替你登录，没有逐次的明确指示就不下单，不替你兑现返利；机票和酒店在预订之前就交还给你。

## 同类项目

<!-- generated:comparison -->
| 项目 | 适用场景 | 能查到什么 |
|---|---|---|
| **[shopping-aggregator](skills/shopping-aggregator/SKILL.md)** | 比较同款商品的到手价，也能比酒店房价和机票 | 按总价排序，列出卖家、库存、购物车里生效的优惠，以及没查到的渠道 |
| [Claude the Price Hunter](https://github.com/gustavohsouza/claude-the-price-hunter#what-it-does) | 用文字或照片在巴西电商平台找同款 | 算上运费、税费和优惠，分别为总价最低和送达最快的方案备好购物车 |
| [Firecrawl Shop](https://github.com/firecrawl/skills/blob/main/skills/workflows/firecrawl-shop/SKILL.md) | 参考商家页面和评测，在预算内挑商品 | 给出推荐理由和来源，列出型号、卖家、价格和评价要点 |
| [maishou](https://github.com/aahl/skills/blob/main/skills/maishou/SKILL.md) | 按关键词搜索淘宝、京东、拼多多等平台 | 可查价格和优惠券，再按商品编号取购买链接 |
| [PriceWin Price Comparison](https://github.com/Price-Win/pricewin-skills-hub/blob/main/skills/pricewin-price-comparison/SKILL.md) | 通过 PriceWin MCP 服务查询指定日期的酒店房价 | 按预订平台列出房价，OpenTravel 房价方案还可查取消期限 |
| [claude-buy-skill](https://github.com/kirvahe/claude-buy-skill#features) | 按名称、照片或描述查商品，内置西班牙商店配置 | 比较单价和历史价，可选择只查资料、加购物车或结账 |

资料核对日期为 2026-12-06，项目链接指向各自的说明。

- 把评估时间固定在 2030 年 1 月 2 日 UTC 12:00，票价 100 美元，加上 10 美元税费、20 美元托运行李费和 10 美元选座费，合计 140.00 美元。 (2026-12-06, [证据](skills/shopping-aggregator/reference/domains/air-travel.md#reproduce-the-sample-total))
- 在全新的配置下，Claude Code 2.1.337 从本地仓库安装并启用了这个插件。复现命令为 `claude plugin install shopping-aggregator --marketplace ./`。 (2026-12-06, [marketplace.json](.claude-plugin/marketplace.json))
<!-- /generated:comparison -->

## 安装

第一条命令在 Claude Code 2.1.275 或更新版本中运行。使用 skills CLI 时，在终端运行第二条即可。

<!-- generated:install -->
```text
/plugin install shopping-aggregator --marketplace DaizeDong/shopping-aggregator
```

```bash
npx skills add DaizeDong/shopping-aggregator
```
<!-- /generated:install -->

只想比价时，给 agent 接上可用的浏览器或商家数据源即可。需要配送地区、购物偏好时，它会直接问你。要保存买家配置、记录订单或让它下单，需要先建私有伴生仓。

请在本项目的本地克隆目录里运行以下命令。需要 Python、`jsonschema>=4.17` 和一份本地 fleet-guards 仓库，其路径由 Git 配置项 `fleet.guards` 指定。把 `<clone>` 换成你克隆到本机的空私有仓库路径。

```bash
pip install "jsonschema>=4.17"
pip install -e "$(git config --get fleet.guards)"
python skills/shopping-aggregator/scripts/config_cli.py init --config-dir <clone>
python skills/shopping-aggregator/scripts/config_cli.py doctor --config-dir <clone>  # 列出每一项要填的值
python skills/shopping-aggregator/scripts/verify_config.py --config-dir <clone>   # 配置填好后显示 READY
```

伴生仓的目录结构见 [layout.json](layout.json)。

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
