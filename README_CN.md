# shopping-aggregator

<!-- generated:badges -->
[![Claude Code: Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757)](https://docs.claude.com/en/docs/claude-code/skills)
[![Version: v1.0.1](https://img.shields.io/badge/Version-v1.0.1-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Config Schema: v1](https://img.shields.io/badge/Config%20Schema-v1-informational)](CONFIG.md)
[![Built with: skill-smith](https://img.shields.io/badge/Built%20with-skill--smith-blueviolet)](https://github.com/DaizeDong/skill-smith)
<!-- /generated:badges -->

按结账时真正要付的钱比较购物方案：每个价格都现场读取、标注时间、经过核验，并且只在你明确指示时下单。

本仓库的权威说明是英文版 [README.md](README.md)，安装方法和使用限制以它为准。

## 它做什么

这是一个 Claude Code skill，用来回答买家的问题：在哪里买最划算、这个价格值不值、要不要等促销、哪张机票或哪家酒店的总价真的最低。它覆盖美国零售、淘宝天猫、京东拼多多、跨境转运、优惠码与插件、机票酒店等购物方向（见[来源索引](skills/shopping-aggregator/reference/sources-index.md)），把实时读取和历史价格交给宿主上已有的工具，自己只负责购物这一层：锁定具体型号和成色，按核验过的优惠叠加后的到手价排序，给卖家和证据分级，在购物车里实测优惠码，并列出所有没能查到的渠道。

## 为什么这样设计

标价排序排出来的是没人真正支付的数字，所以排名一律按到手价；延迟返利可能落空，只列在旁边。查不到、需要登录或已失效的来源都会在报告里写明原因，不会悄悄漏掉。每位买家的市场、会员和下单权限只存放在私有伴生仓的配置根里，公开仓库里没有任何真实记录。完整的设计取舍见 [PHILOSOPHY.md](PHILOSOPHY.md)。

## 安装

在 Claude Code 里运行 `/plugin install github:DaizeDong/shopping-aggregator`。配置脚本需要 `jsonschema>=4.17` 和本机 fleet-guards 检出提供的 `fleet_guards` 包，初始化和体检步骤见 [README.md](README.md#install)，每一项配置、默认值和设置方法见 [CONFIG.md](CONFIG.md)。

## 文档

- [SKILL.md](skills/shopping-aggregator/SKILL.md)：完整流程与质量护栏
- [PHILOSOPHY.md](PHILOSOPHY.md)：设计原则与取舍
- [ROADMAP.md](ROADMAP.md)：已承诺的后续工作
- [CHANGELOG.md](CHANGELOG.md)：版本记录

## 致谢与引用

本仓库用 [skill-smith](https://github.com/DaizeDong/skill-smith)（MIT）构建，shopping-aggregator 使用自己的 [LICENSE](LICENSE)。引用 shopping-aggregator 请用 [CITATION.cff](CITATION.cff)（GitHub 上的 "Cite this repository"）。

## 许可

MIT，见 [LICENSE](LICENSE)。
