# codebear-skills

Personal plugin marketplace & collection of custom Agent Skills.

## Plugins & Skills

| Plugin | Version | Description |
| --- | --- | --- |
| [`viral-product-images`](plugins/viral-product-images/skills/viral-product-images/SKILL.md) | `1.0.0` | 欧美市场爆款产品图全自动产线：跨品类独立站 PDP 黄金 7 图 + Meta 高转化投流静图，底图与极简排版分离，无缝衔接视频产线。 |
| [`viral-product-video`](plugins/viral-product-video/skills/viral-product-video/SKILL.md) | `1.1.0` | 跨品类商品真实推广视频与口播 UGC 全自动产线：同款爆款检索、逐秒抽帧与台词转写、Audio-First 单母带配音、多图锚定关键帧与对口型分镜质检、四轨混音精剪与三比例静图交付。 |
| [`temu-miaoshou-listing`](plugins/temu-miaoshou-listing/skills/temu-miaoshou-listing/SKILL.md) | `1.1.0` | 通过妙手ERP自动化向Temu全托管店铺上品：采集箱定位、必填项填写、图片合规检查、供货价定价规则、SKU控制、按店铺发布与发布失败修复。 |
| [`lotmi-ozon-ops`](plugins/lotmi-ozon-ops/skills/lotmi-ozon-ops/SKILL.md) | `1.0.0` | Lotmi（Ozon Global）俄区跨境全链路实战运营：rFBS/GLS 实重核价与 Ozon 免费补贴翻绿、100 分俄语首图/原生 3:4 双视频/俄语 PDF 镜像解锁、搜索专用 CPC 与零预充评价破零，以及全后台静默巡检与实时 API 速查。 |
| [`booknook-tiktok-shop-ops`](plugins/booknook-tiktok-shop-ops/skills/booknook-tiktok-shop-ops/SKILL.md) | `2.0.0` | 书立（DIY Book Nook）美区跨境 TikTok Shop 专属实战运营：2–5 lb 四段全成本核价与混合运费建模、考察期类目/物流/CPC 排雷、前 38 字 SEO 与纯白底 9 图/0–2s 亮灯钩子、BookTok/微缩 V2.0 精准零寄样达人引擎与 R2+Resend 二创闭环、非原创申诉与 0 播排障、Product GMV Max 真实 ROI 护栏及后台静默巡检。 |
| [`booknook-google-ads-ops`](plugins/booknook-google-ads-ops/skills/booknook-google-ads-ops/SKILL.md) | `1.0.0` | 书立（DIY Book Nook）跨境独立站 Google Ads 与 GMC 专属冷启动实战：GMC 虚假陈述 97h 解冻与冻结/稳定门禁、美区 Book Nook 四象限选词与 Rolife/Cutebee/Fifijoy 跨平台外溢截流（拉黑 Tonecheer）、书立五层共享否词（含西语与 BookTok IP）与合规 RSA、Standard Shopping 分层控价防偏科、Clarity+日志爬虫排伪、移动短屏 CRO 与统计学止损测真闭环。 |
| [`led-mirror-dtc-ops`](plugins/led-mirror-dtc-ops/skills/led-mirror-dtc-ops/SKILL.md) | `1.0.0` | LED 镜子（LED 化妆镜 / 5000mAh 无线壁挂摇臂镜 / 1X·10X·30X 放大台镜 / 好莱坞镜 / 淋浴凑单镜）美区跨境独立站专属全链路实战运营手册：带电实重核价、WP/Woo+静态建站与移动 CRO、PayPal/Stripe 收款、Google Ads/GMC/Meta 投流与 Zadro/Simplehuman/Fancii 竞品复盘、Klaviyo/SEO/Make 分发、安全加固与日志脱水验真。 |
| [`temu-store-audit`](plugins/temu-store-audit/skills/temu-store-audit/SKILL.md) | `1.0.0` | Temu 跨境全托/多店全后台静默只读体检与诊断工作流：多店防串店隔离、V5 收入因子与上新漏斗拆解、履约账单/C级限制提现/资金冻结排查、热销款断货与合规禁售核验、5倍售后惩戒定位、22列精确解析与 P0/P1/P2 修复路线图报告。 |

## Directory Structure

```text
.
├── .claude-plugin/
│   └── marketplace.json
├── assets/
│   ├── viral-product-images/icon.png
│   ├── viral-product-video/icon.png
│   ├── temu-miaoshou-listing/icon.png
│   ├── lotmi-ozon-ops/icon.png
│   ├── booknook-tiktok-shop-ops/icon.png
│   ├── booknook-google-ads-ops/icon.png
│   ├── led-mirror-dtc-ops/icon.png
│   └── temu-store-audit/icon.png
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
    ├── temu-miaoshou-listing/
    │   ├── .zcode-plugin/plugin.json
    │   ├── .claude-plugin/plugin.json
    │   ├── plugin.json
    │   ├── assets/logo.svg
    │   └── skills/temu-miaoshou-listing/
    │       └── SKILL.md
    ├── lotmi-ozon-ops/
    │   ├── .zcode-plugin/plugin.json
    │   ├── .claude-plugin/plugin.json
    │   ├── plugin.json
    │   ├── assets/logo.svg
    │   └── skills/lotmi-ozon-ops/
    │       ├── SKILL.md
    │       └── references/
    ├── booknook-tiktok-shop-ops/
    │   ├── .zcode-plugin/plugin.json
    │   ├── .claude-plugin/plugin.json
    │   ├── plugin.json
    │   ├── assets/logo.svg
    │   └── skills/booknook-tiktok-shop-ops/
    │       ├── SKILL.md
    │       ├── references/
    │       └── scripts/
    ├── booknook-google-ads-ops/
    │   ├── .zcode-plugin/plugin.json
    │   ├── .claude-plugin/plugin.json
    │   ├── plugin.json
    │   ├── assets/logo.svg
    │   └── skills/booknook-google-ads-ops/
    │       ├── SKILL.md
    │       └── references/
    ├── led-mirror-dtc-ops/
    │   ├── .zcode-plugin/plugin.json
    │   ├── .claude-plugin/plugin.json
    │   ├── plugin.json
    │   ├── assets/logo.svg
    │   └── skills/led-mirror-dtc-ops/
    │       ├── SKILL.md
    │       └── references/
    └── temu-store-audit/
        ├── .zcode-plugin/plugin.json
        ├── .claude-plugin/plugin.json
        ├── plugin.json
        ├── assets/logo.svg
        └── skills/temu-store-audit/
            ├── SKILL.md
            ├── references/
            └── scripts/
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
/plugin install booknook-tiktok-shop-ops@codebear-skills
/plugin install booknook-google-ads-ops@codebear-skills
/plugin install led-mirror-dtc-ops@codebear-skills
/plugin install temu-store-audit@codebear-skills
```

### Manual Installation

Copy any skill folder under `plugins/<name>/skills/<name>/` into your agent's skills directory (for example, `.agents/skills/` in a workspace or your global skills folder).
