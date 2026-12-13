# codebear-skills

Personal plugin marketplace & collection of custom Agent Skills.

## Plugins & Skills

| Plugin | Version | Description |
| --- | --- | --- |
| [`viral-product-images`](plugins/viral-product-images/skills/viral-product-images/SKILL.md) | `1.0.0` | 欧美市场爆款产品图全自动产线：跨品类独立站 PDP 黄金 7 图 + Meta 高转化投流静图，底图与极简排版分离，无缝衔接视频产线。 |
| [`viral-product-video`](plugins/viral-product-video/skills/viral-product-video/SKILL.md) | `1.0.0` | 跨品类商品真实推广视频全自动产线：同款爆款检索、逐秒抽帧拆解、多图锚定关键帧与分镜视频质检、精剪成片与三比例静图交付。 |
| [`temu-miaoshou-listing`](plugins/temu-miaoshou-listing/skills/temu-miaoshou-listing/SKILL.md) | `1.1.0` | 通过妙手ERP自动化向Temu全托管店铺上品：采集箱定位、必填项填写、图片合规检查、供货价定价规则、SKU控制、按店铺发布与发布失败修复。 |
| [`lotmi-ozon-ops`](plugins/lotmi-ozon-ops/skills/lotmi-ozon-ops/SKILL.md) | `1.0.0` | Lotmi（Ozon Global）俄区跨境全链路实战运营：rFBS/GLS 实重核价与 Ozon 免费补贴翻绿、100 分俄语首图/原生 3:4 双视频/俄语 PDF 镜像解锁、搜索专用 CPC 与零预充评价破零，以及全后台静默巡检与实时 API 速查。 |

## Directory Structure

```text
.
├── .claude-plugin/
│   └── marketplace.json
├── assets/
│   ├── viral-product-images/icon.png
│   ├── viral-product-video/icon.png
│   ├── temu-miaoshou-listing/icon.png
│   └── lotmi-ozon-ops/icon.png
├── README.md
└── plugins/
    ├── viral-product-images/
    │   ├── .zcode-plugin/plugin.json
    │   ├── .claude-plugin/plugin.json
    │   ├── plugin.json
    │   ├── assets/logo.svg
    │   └── skills/viral-product-images/
    │       ├── SKILL.md
    │       └── scripts/
    ├── viral-product-video/
    │   ├── .zcode-plugin/plugin.json
    │   ├── .claude-plugin/plugin.json
    │   ├── plugin.json
    │   ├── assets/logo.svg
    │   └── skills/viral-product-video/
    │       ├── SKILL.md
    │       └── scripts/
    └── temu-miaoshou-listing/
        ├── .zcode-plugin/plugin.json
        ├── .claude-plugin/plugin.json
        ├── plugin.json
        ├── assets/logo.svg
        └── skills/temu-miaoshou-listing/
            └── SKILL.md
    └── lotmi-ozon-ops/
        ├── .zcode-plugin/plugin.json
        ├── .claude-plugin/plugin.json
        ├── plugin.json
        ├── assets/logo.svg
        └── skills/lotmi-ozon-ops/
            ├── SKILL.md
            └── references/
```

## Usage

### Add as a Plugin Marketplace

Add `https://github.com/LZH0713/codebear-skills.git` (or `LZH0713/codebear-skills`) as a custom plugin marketplace, then install individual plugins:

```bash
/plugin marketplace add LZH0713/codebear-skills
/plugin install viral-product-images@codebear-skills
/plugin install viral-product-video@codebear-skills
/plugin install temu-miaoshou-listing@codebear-skills
/plugin install lotmi-ozon-ops@codebear-skills
```

### Manual Installation

Copy any skill folder under `plugins/<name>/skills/<name>/` into your agent's skills directory (for example, `.agents/skills/` in a workspace or your global skills folder).
