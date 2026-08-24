# Company of Heroes 3 PvE Mini Mods

《Company of Heroes 3》PvE 经济、人口与回收机制 Mod 源码。项目拆分为一个
Game Mode 和一个 Tuning Pack，使用 Essence Editor 分别构建。
该模组使用Codex和对应的gpt5.6 sol制作,完全公开,大家可随意搬运和自制

## Projects

- `PVE_MINI_GAME_MODE`：可选人口上限、初始资源、资源收入、指挥官点数和步兵撤离退款。
- `PVE_MINI_TUNING`：步兵/载具/重武器/防御设施人口调整，以及建筑回收和载具撤离。
- `tools`：从本机 Reference Attributes 生成和校验 Tuning Pack 覆盖文件的脚本。
- `CoH3_PVE_SPLIT_HANDOFF.md`：当前规则、验证状态与游戏内测试清单。

## Lobby Options

`PVE_MINI_GAME_MODE` 在自定义 PvE/Skirmish 大厅提供六个简体中文下拉选项，
所有选择对人类玩家和 AI 玩家同时生效：

- 初始人力：1500 / 2500 / 3500（默认）/ 5000 / 7500 / 9999
- 初始弹药：1200 / 1600（默认）/ 2500 / 4000 / 6000 / 9999
- 初始油料：800 / 1200 / 1600（默认）/ 2500 / 4000 / 9999
- 资源收入倍率：1 倍 / 1.5 倍 / 2 倍（默认）/ 3 倍 / 5 倍
- 初始战斗群技能点：0 / 12 / 24（默认）/ 32
- 人口上限：100 / 150 / 200（默认）/ 250 / 300 / 500

## Build

1. 使用 Company of Heroes 3 Essence Editor 打开两个 `.coh3mod` 工程。
2. 分别 Build `PVE_MINI_TUNING` 和 `PVE_MINI_GAME_MODE`。
3. 在自定义 PvE/Skirmish 大厅中同时启用 Game Mode 与 Tuning Pack。

`_coh3_reference` 不属于本仓库。它包含本地参考数据和第三方仓库，生成脚本默认
从该目录读取 Reference Attributes；如需重新生成覆盖文件，请自行准备对应的
CoH3 Reference Attributes。仓库已经包含当前生成的可构建 XML 源码。

Essence Editor 的 `archives/`、`cache/` 和顶层 `.sga` 属于本机构建产物，已通过
`.gitignore` 排除。
