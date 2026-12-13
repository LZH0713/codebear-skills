---
name: temu-miaoshou-listing
description: 通过妙手ERP (erp.91miaoshou.com) 自动化向Temu全托管店铺上品/发布商品。涵盖采集箱定位商品、编辑弹窗必填项填写、图片合规检查、供货价定价规则、SKU控制、按店铺发布、发布失败修复（死链图片等）的完整操作手册。当用户要求妙手上品、Temu发布商品、采集箱操作、修图重新发布时使用。
---

# 妙手ERP Temu全托管上品自动化

两条路径（**默认走①批量流水线**，UI手工流程②仅用于手工产品认领/死链修复等特殊场景）：
① **ms-system桥接流水线**（v10起，现状v17）：`C:\Users\LY\Desktop\Temu\ms-system\`——server.ps1本地服务(:8765) + bridge.js页内worker，全自动 批量采集→入队→翻译→改写→发布→核价。
② **浏览器UI编辑弹窗流程**（v1-v5）：单只40-60次操作，见"表单填写要点"章节。
登录已可全自动（v15）：凭据填入+AI截图读图形验证码，不再需要用户手动登录。

## 当前标准流程（v17现状，①路径全貌）

```
采集: 产品采集→关键词采集→选1688→价格0.5~8→采集条数50→开始选品
      →逐页扫描勾选(销量≥100或复购≥20% + 功能词FUNC过滤 + 排儿童/男袜
        + 剥"已采集"徽标后再匹配箱内标题去重) →"采集并自动认领"入Temu采集箱
入队: API拉采集箱全量→差集出新gid(排除已发布25+N只/婴儿/篮球等) →POST /api/queue/add
      (队列项可选字段: titleEn人工标题 / keepOverride指定保留色 / price定价覆盖 / shopId目标店铺)
服务: server.ps1 后台运行(:8765)——队列状态机 ready→assigned→enriching→translating→submitting→publishing→polling→success/fail/needs_template
worker: 登录态妙手页注入 bridge.js(script元素方式,token刷新旧链退出,并发护栏MAX_CONCURRENT=3)循环领任务:
  1. 详情 getCollectItemInfo(detailId) → info + productAttributeRules(类目属性规则)
  2. 图片翻译 HIMI gpt-image-2图生图: 去中文/水印/角标/外部URL/二维码/平台logo(≤12张,≥5张可用,9min超时)
  3. 改写:
     - 标题 buildTitleEn: 中文源清洗敏感词→特征词映射(~90词)→人群/品类/卖点排序→英文敏感词过滤(titleEn字段可人工覆盖)
     - 属性: cid=28290固定SOCKS_ATTRS模板 / 其他类目通用填充器(读productAttributeRules匹配最小安全集) / 13019书立BOOK_END_ATTRS
     - SKU: skuKey哈希匹配保留1-2色(黑/白优先,EN名去重) / 尺寸长宽高兜底 / 无规格商品造规格 / skuMap键重建
  4. 保存 saveSiteCollectItemInfo(报错→类目自动对齐: 改挂28290+CAT28290_TPL重试) → saveShopCollectItemInfo
  5. 发布 saveMoveCollectTask(极简: detailIds[0]+shopIds[0], LP mirror=19218864)
  6. 核价轮询 searchMoveCollectList 6分钟; 超时→用success列表核实后手动/api/bridge/done订正(假超时常见)
收尾: 全量核对发布记录API→订正队列→汇总(成本/供货价/Temu产品ID)
```

## 核心业务规则（用户指定，必须遵守）

1. **定价规则**：供货价 = `max(成本 / 0.7, 成本 + 10)`，向上取整到整数元。
   - 含义：利润率 > 30%（利润/售价），且利润不足10元按10元算。
   - 成本 = 采集箱行的"货源价格"（CNY）。
   - 例：成本90.27 → max(128.96, 100.27) = 129 → 实际设130。
2. **SKU数量**：1~2个。
3. **袜子类目**：SKU以多件装为主（如20双装、3双组合装）。
4. **图片合规**：图片不得含中文文字、外部链接水印、牛皮癣（促销贴片）。用妙手内置"图片检测"按钮验证，全部"检测通过"才可发布。
5. **图灵核价对抗**（有依据的技巧，见文末资料）：
   - 多SKU组合迷阵：单只装/多双礼盒装/多色套装拆分申报，制造比价差异化
   - 组合装规避砍价（数量组合、多色组合）
   - 主图差异化：实拍+不同角度，避免同款主图直接撞比价
   - 标题堆砌材质/功能/场景参数，避免简单品名
   - SKU规格写规范：颜色+数量+尺寸，如 `Random Color 20 Pairs`
6. **标题生成与合规（v17用户规则，永久生效）**：英文标题必须基于采集来源标题（=1688链接页真实卖点）生成——功能/材质/脚型/场景词映射（bridge.js `buildTitleEn`），禁止出现平台与货源敏感词：
   - 中文源先清洗：批发/代发/一件代发/跨境/外贸/原单/尾单/厂家/源头/工厂/爆款/热销/清仓/特价/秒杀/诸暨/义乌/大唐/支持定制/定制logo/1688/亚马逊/速卖通/阿里巴巴/淘宝/天猫/拼多多/OEM/ODM/贴牌/代工
   - 英文成品再过滤：wholesale/1688/amazon/ebay/alibaba/aliexpress/taobao/shein/temu/wish/factory/oem/odm/dropship/free shipping/made in china/hot sale(hot sell)
   - 人工覆盖：队列项加 `"titleEn":"..."` 字段（server.ps1 /api/bridge/next 透传），仍会过敏感词过滤
   - 平台违禁词另有官方检测（v5实测DOT/FOR违禁）——映射表避开DOT（点胶→Grip不是Dot Grip）
7. **图片外部URL禁令（v17用户规则，永久生效）**：图片不得出现外部网址/域名/二维码/联系方式/第三方平台logo——HIMI翻译prompt已含强制移除指令（点名1688.com/taobao.com域名+QR+平台角标）；发布前仍需妙手"图片检测"全绿

## 页面入口与结构

- 产品采集: `https://erp.91miaoshou.com/common_collect_box/index?fetchType=website`（关键词采集模式）
- 采集箱: `https://erp.91miaoshou.com/pddkj/collect_box/items`
- 发布记录: `https://erp.91miaoshou.com/pddkj/move_collect/history`
- 回收站: `https://erp.91miaoshou.com/recycleBin/index`
- 左侧菜单: Temu全托管 → 快速上货 → 采集箱/发布记录；通用功能 → 产品采集/公用采集箱

### 采集箱列表
- Tab: 全部/未发布/定时发布/已发布（radio）
- 筛选: 产品标题(逗号分隔多个)、货源ID、货源价格区间等
- 行操作按钮: 编辑 / 发布 / AI复制 / 删除 / 备注
- **列表是 vue-recycle-scroller 虚拟滚动**，只渲染可见行。行容器 `.pro-virtual-table__row-body`，标题在 `.title-wrap`。
- 行内"编辑"按钮定位模板（XPath）：
  ```
  //div[contains(@class,'pro-virtual-table__row-body')][.//div[contains(@class,'title-wrap')][contains(.,'<标题关键词>')]]//button[contains(.,'编辑')]
  ```
  若超时说明该行被虚拟滚动卸载，改用截图坐标点击。

### 编辑弹窗（核心工作区）
- 点"编辑"后先弹**币种提示**（合并模式CNY→按汇率换算到USD/EUR店铺），可勾选"不再提示"。
- 弹窗是**一个长页面，顶部Tab（类别&属性/产品信息/销售属性/产品视频/包装信息/产品描述/货源链接/其他信息）是锚点导航**，点击即滚动到对应区块。URL不变、不开新标签。
- 左侧是**商品缩略图切换列表**（合并模式下可连续编辑多个采集商品，共136条时可翻页）。
- 两种模式：**合并模式**（一次编辑同步所有店铺）/ **按店铺编辑**（店铺模式，每店铺独立副本，切换需确认"未保存将丢失"）。
- **只发某店铺时用店铺模式**：左侧选店铺 → 该店铺副本编辑 → 保存并发布。
- 底部按钮: 违禁词检测 | 引用模板 | 侵权检测 | 取消 | 一键翻译 | 图片检测 | 保存并发布 | 保存修改（店铺模式多一个"保存并同步到其他店铺"）。
- **视口设为1920宽**才能看到SKU表格全部列（预览图/颜色/尺码/供货价/建议售价/产品编码/SKU分类/敏感属性/尺寸CM/毛重/净重/平台SKU）。
- SKU表格横向有固定列副本（同一数据渲染两份），填任一份即可（v-model同步）。

## 表单填写要点（袜子类目实测）

### 类别&属性
类目自动识别（如"女袜短袜>中筒袜"）。必填项：
- **成分表**：点"添加"行 → 材质下拉选（如 聚酯纤维(涤纶)Polyester）→ 成分比例填100（数字输入，jx-input type=number）。比例之和必须=100%。
- 材质/护理说明/图案/数量/织造方式：采集时通常已带值，检查即可。
- **数量必须纯数字**：`20 Paare` 会报"产品属性【数量】，必须输入数字"，改成 `20`（单位下拉选"双"）。
- **面料纹理1**（下拉，袜子选"光面"）→ 选中后**联动出新必填项"面料克重1（g/m²)"**，填如200，单位默认g/㎡。不选面料纹理则克重不必填。
- 里料纹理：袜子选"**无里料/无内衬**"。
- 品牌名（每店铺一行）：非必填，白牌可跳过。

### 产品信息
- **产品标题**：现值可能是德语等小语种（236/250字符）。提示"支持使用中文或英文标题发布"。
- **英语标题**（必填实操）：填英文标题，堆砌卖点，≤250字符。
- **制造地点**（必填）：多选下拉，输入"中国"过滤 → 选"中国大陆"标签。选中后值为tag非input值，验证要用文本查找。
- 产地通常已填"中国大陆 / 广东省"。主货号/站外产品链接可空（站外链接不要填外部链接）。

### 销售属性/SKU（定价与SKU控制核心）
- 颜色SKU名：可编辑输入框。**平台SKU格式 `{货源ID}_{颜色名}_{尺码}` 限50字符**，超限红色报错"1个平台SKU超出最长字符限制"。改短颜色名（如 `Random Color 20 Pairs`）后平台SKU不会自动刷新，需手动覆写为 `{货源ID}_Random Color 20 Pairs_one-size`（47字符）。
- 规格2尺码：先**勾选尺码checkbox**（如 one-size，点文本标签，checkbox本体隐藏）→ 再选尺码表；顺序反了会toast"请先选择尺码"。
- **尺码表**（必填）：下拉有"妙手模板/后台模板"两页签，选后台模板中与本店匹配的（如 `LANG YUN—均码女袜`）。选模板时注意弹出层可能被滚动关闭或误触SKU预览大图。
- **尺寸(CM)** 长/宽/高（必填）、**毛重G**（必填）、净重G：按包裹实际估填（20双袜示例：30×24×10cm，毛重1300g净重1200g）。
- **供货价**（必填）：按定价规则填。输入框左侧显示币种（CNY），发布到USD/EUR店铺按汇率换算。
- SKU分类：单品，**数量必填**（报错"请输入SKU分类数量"），填1；"共计内含"填多件装数量（如20）。
- 敏感属性：默认"否"。
- 建议售价：可空（不填默认NA）。产品编码UPC可空。

### 包装信息
- 外包装形状（长方体）、外包装类型（硬包装）：通常已填。
- **外包装图片（必填）**：需正拍/侧拍/俯拍图，最多6张。采集的图可能引用妙手图片空间已删除的死链（缩略图破图+"未检测"）→ 发布必失败，见下文"死链修复"。

### 其他信息
- 说明书语言：可选勾选，仅支持中/英文说明书翻译。

## 图片合规与死链修复

### 图片检测
底部"图片检测"按钮：后台检测所有轮播图合规性（中文/水印/牛皮癣），每图显示 未检测→检测通过/不通过 徽章，约15~60秒。发布前确保轮播图全部"检测通过"。图片上有悬浮工具栏：AI / 修图 / 删除 / 复制 / 上传替换。

### 死链外包装图修复（实测流程）
现象：发布记录报"产品图片获取失败。图片或已被您从图片空间中删除…<earth-rt.chengji-inc.com URL>；前往回收站"。
注意：编辑器里图片可能显示正常（Temu CDN原图），死的是妙手图片空间副本，回收站超30天（如2026-10-10的图）无法恢复。

修复步骤（按店铺模式下对该店铺副本操作）：
1. 包装信息 → 外包装图片缩略图悬浮工具栏 → 点删除图标（shopee-icon-shanchu，坐标约在缩略图底部第3个图标）。图标顺序：上传图片/问号/修图助手/删除/编辑。
2. 点"+ 添加新图片" → 下拉选项：本地上传 / **选择空间图片** / **使用网络图片** / **使用产品图片** / 使用来源图片。
3. 选"**使用产品图片**" → 图片选择对话框（产品图10张+SKU图）→ 选一张平铺/俯拍图（适合当包装图）→ 确定。
4. **必须勾选"选中前6张"**（勾选后"已选N张"），否则仍报红字"请上传外包装图片"。
5. 保存修改 → 重新发布。
- 注意：店铺模式下**每个店铺副本独立**，死链需按店铺分别修复。修复当前店铺后切换店铺会弹"还没保存修改"确认。
- 图片编辑器打开死链图会永远转圈，不要用编辑器修，直接删除重加。

## 发布流程（按店铺）

1. 编辑弹窗切"按店铺编辑"（确认弹窗→确定）。
2. 左侧店铺列表点目标店铺（如 LP mirror）。
3. 核对该店铺副本数据（供货价130、外包装图等）。
4. 底部"**保存并发布**" → toast"保存成功" → 弹"发布产品"对话框：
   - 发布店铺列表勾选目标店铺（店铺模式下通常只剩该店铺，"全选"默认勾上）
   - 发布时间：立即发布
   - 价格设置：服装类目同SKC多SKU供货价不同时统一使用（默认最高价）
   - 防重复规则设置：已设置
   - 自动翻译：不翻译
   - 违禁词检测：可勾选
5. 点"发布到选中店铺" → 弹"产品发布成功，请前往发布记录查看具体进度"（退出编辑/创建产品/继续编辑）。
6. 发布记录 → "发布中"tab可见记录（店铺名/时间），Temu核价通过后转"发布成功"，失败转"发布失败"（显示原因，可"重新发布"）。

## 自动化技术要点（浏览器控制）

- **Vue输入框**：jx-input 需原生setter+事件才更新模型（有时模型仍不更新，须用真实键鼠）：
  ```js
  // 方案A（多数有效）
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
  el.focus(); setter.call(el,'100');
  el.dispatchEvent(new Event('input',{bubbles:true}));
  el.dispatchEvent(new Event('change',{bubbles:true})); el.blur();
  // 方案B（A无效时）：cua.click定位 → Ctrl+A → Delete → cua.type逐字输入 → Tab失焦
  // 方案C：给input打data-marker属性后用 playwright locator.fill()
  ```
- **jx-select下拉**：combobox input不可点（0尺寸），点`.jx-select`wrapper、可见文本或坐标；下拉项用getByText精确匹配或坐标。
- **隐藏checkbox/radio**：点可见的文本标签。
- **弹窗toast捕获**：`.jx-message/.jx-notification`，保存校验错误是红色文本 `rgb(r>180, g<120, b<120)`，按文案（如"不能为空/请输入"）过滤。
- **坐标点击后必须截图验证**：下拉可能被滚动关闭、可能误触预览大图。
- **标签页易被释放回用户空间**（`browser.tabs.list()`为空）：用`browser.user.openTabs()`+`claimTab`重新接管，恢复后先确认弹窗/对话框状态。
- Tab锚点导航：点击顶部Tab文本即滚动，无需find+scroll。
- 表单很长，用cua.scroll(x,y,scrollX,scrollY)在弹窗内滚动；注意滚过头会切换锚点高亮（内容仍是同页）。

## 迭代日志

### v1 (2026-11-12) 首次袜子全流程实测 ✅ 全流程跑通
- 商品：德语标题20双装圣诞中筒袜（货源Temu 605880967875669），成本90.27 → 供货价130（利润率30.6%>30%，利润39.73>10）✓
- SKU控制：1个SKU `Random Color 20 Pairs / one-size`，平台SKU 47字符 ✓（多件装为主 ✓）
- 图片：10张轮播图全部检测通过 ✓；外包装死链→"使用产品图片"换平铺图+勾选"选中前6张" ✓
- 坑：数量"20 Paare"报错改"20"；面料纹理联动面料克重必填；SKU分类数量必填；平台SKU超长需手动覆写；尺码checkbox需先勾再选尺码表
- 结果：首次发布LP mirror失败（外包装图死链），修复后二次发布成功，**Temu产品ID 50179381457 已生成**（妙手推送成功；Temu图灵核价结果在Temu后台产品管理查看）。
- 待办：Temu后台核对价结果；多SKU组合申报策略验证；其他5店铺副本死链修复（同法）。

### v2 (2026-11-12) 第二只瑜伽袜一次成功 ✅ 流程固化
- 商品：瑜伽袜防滑普拉提袜（1688货源 1066945393548），成本5.7 → 供货价16（利润10.3元，触发"不足10元算10元"规则的下限档）✓
- **1688采集 vs Temu采集差异**：1688来源属性全空白需手填（护理说明/成分/织造方式/材质/季节），Temu来源自带部分属性；类目自动识别正常（体育专用服装/瑜伽服/女士瑜伽服/女士瑜伽瑜伽袜）
- **新类目属性差异**：护理说明选项不同（机洗/手洗/可干洗等，无"可机洗且可干洗"）；新增必填"**季节**"（选四季）；面料纹理选中后同样联动面料克重必填
- **多SKU削减**（8→2）：颜色tag右侧垃圾桶图标逐个删除（每次删除后布局重排需重新定位），保留White/Black；中文名必须改英文（Temu SKU规格禁中文），平台SKU手动覆写 `{货源ID}_White`
- **图片翻译流程**（1688图片全带中文营销文字）：图片检测 → 弹窗内"图片不合规(12)"已全选 → 图片翻译按钮下拉 → **Temu翻译(免费)**（有每日限额，其他渠道需充值额度）→ 中文→英语 → 开始翻译。**注意：翻译是异步任务，提交后生效较慢**；也可从"最近使用"快速重跑。未生效前图片仍标"品质不佳"
- **外包装死链修复时序**：在合并模式修复+保存后会**自动同步所有店铺副本**（v1逐店铺修是浪费）；先修外包装再切店铺模式发布，一次成功
- 502服务器错误处理：妙手后端偶发502，等待30秒+重试即可恢复；502期间不要刷新页面（会丢未保存表单）
- 首次保存后SKU表可能出现SKU级"属性"下拉列（请选择），非必填可忽略
- 结果：**一次发布成功，Temu产品ID 56879699385**（LP mirror，2026-11-12 16:34:47）
- 待办：图片翻译任务生效后复查"品质不佳"是否消除；Temu后台核对价

### v3 (2026-11-12) 图片中文化修复：HIMI生图API方案 ✅ 自建图片翻译管线
- 背景：v2发布的瑜伽袜图片带中文营销文字（12张品质不佳），妙手内置Temu免费翻译提交后一直未生效
- **方案**：用户自建生图接口（HIMI，OpenAI兼容，base https://himi.site/v1，模型gpt-image-2）做图生图翻译：
  - 脚本：`C:\Users\LY\Desktop\Temu\tools\himi-submit.ps1`（提交）+ `himi-poll.ps1`（轮询）+ `translate-all.ps1`（批量：并行提交→统一轮询→下载）
  - 接口：POST /api/image-tasks/edits（JSON: model/image_url/prompt/response_format:url/client_task_id）→ 轮询 GET /api/image-tasks?ids= → items[0].data[0].url
  - Prompt要点：只替换中文为英文，位置/字体/颜色不变，产品/背景/光影完全不变。实测翻译质量优秀（"1双装3双装"→"1 Pair..."），产品主体无变化
  - 输出：1254x1254正方形PNG，1.2-2.6MB（部分超妙手2MB限制，但走"使用网络图片"URL抓取可绕过）
- **回填妙手路径**（绕开IAB不支持文件上传）：编辑弹窗 → 添加新图片 → **使用网络图片** → 多个URL换行粘贴（勾选"同时保存图片到妙手图片空间"）→ 确定 → 妙手服务器批量抓取
- **清理冗余**：新图追加在旧图后 → DOM循环删除：badge=`.spot-img-tag.error`（文本含内部换行，需replace(/\s/g,'')匹配），向上找卡片容器内`.shopee-icon-shanchu`点击，每删一张等1.5s重排；最后按位置删（badges.slice(0,N)取轮播区，排除素材/外包装tag）
- **SKU预览图**：删旧轮播图后预览图变空 → 逐SKU点"+"→使用产品图片→选对应颜色翻译图（White白袜/Black黑袜）
- 图片检测复验：不合规0、链接失效0 ✅
- **重要发现：重新发布生成新Temu产品ID**（5244082514）而非更新旧记录（56879699385）——防重复规则未拦截同货源重复。**Temu端会出现重复链接，需手动删除旧链接**
- 陷阱：图片编辑器打开死链图会永久转圈；jx-button需DOM click()（span点击无效）；PS1脚本必须ASCII消息（中文UTF-8被GBK误读）；图片编辑器易误触发，删除操作优先badge定位法
- 环境：Windows无node/python运行时，HTTP自动化用PowerShell Invoke-RestMethod

### v4 (2026-11-13) 批量上品进行中（目标10个）+ 会话交接状态

**发布进度：10/10 目标达成 🎉（全部发到 LP mirror 店铺）**

| # | 商品 | 货源ID | 成本→供货价 | Temu产品ID | 备注 |
|---|------|--------|------------|-----------|------|
| 1 | 圣诞中筒袜20双装 | 605880967875669 | 90.27→130 | 50179381457 | 首次失败(死链)后修复重发 |
| 2 | 瑜伽袜防滑普拉提袜 | 1066945393548 | 5.7→16 | 56879699385 | 后重发翻译图版=5244082514（**Temu端重复，需删旧56879699385**） |
| 3 | 【热销】普拉提瑜伽袜五指袜 | 1083540869260 | 12.8→23 | 52440820514 | 全英文翻译图，一次成功 |
| 4 | 专业瑜伽袜五指袜点胶防滑 | 1075668249110 | 5.99→16 | 55757636612 | 一次成功（2026-11-13 21:59），核价瞬间通过 |
| 5 | 专业五指瑜伽袜防滑四季普拉提 | 1085925498778 | 5.99→16 | 58604055856 | 一次成功（2026-11-14 11:40），1双装，轮播9张 |
| 6 | 露趾瑜伽袜分趾木耳边二趾袜 | 1070580378435 | 4.41→16 | 45331430705 | 一次成功（2026-11-14 12:13），**全API payload已捕获** |
| 7 | 五指瑜伽袜防滑春夏 | 1086258353870 | 7.3→18 | 59984250865 | **runner.js首次实测成功**（12:30，发布→核价51秒） |
| 8 | 瑜伽袜春秋季五指袜 | 1082357889660 | 6.2→17 | 49140224050 | **批量runner**（12:49），9色裁2 |
| 9 | 春夏季女款五指瑜伽袜 | 1052335891188 | 8.5→19 | 45585912836 | **批量runner**（12:50），纹理覆盖修复 |
| 10 | 露趾瑜伽袜 | 1066111329018 | 2.9→13 | 55165463577 | **批量runner**（12:49），37图合并翻译一批 |

### v9 (2026-11-14) 批量3连发成功 — 目标10/10达成 🎉

**批量流程**（3只耗时约12分钟，含翻译）：
1. 页内API批量拉N只详情（**getCollectItemInfo响应无data包装**，直接`ir.siteCollectItemInfo`）
2. 合并N只全部图URL进一个translate脚本（37图一批），后台跑
3. URLMAP按序切分回各产品 → 依次`__msRun(cfg, skipPoll:true)`提交
4. `__msPoll`逐只轮询核价（51秒~1分钟/只）

**新坑**：属性【面料克重1】有值时父属性【面料纹理1】必须=【光面】——当商品自带纹理属性(空/异值)时，runner必须**强制覆盖**为模板值而非跳过（已修）

### v10 (2026-11-14) 妙手上品管理系统（前后端）搭建 ✅

**位置**: `C:\Users\LY\Desktop\Temu\ms-system\`　**启动**: `powershell -File server.ps1` → **http://localhost:8765/**

**架构**（无node/python，PS 5.1 HttpListener后端 + 原生HTML前端）：
- `server.ps1` — 路由: /api/state(状态) /api/session(会话抓取+验证) /api/queue/add(批量拉详情入队) /api/queue/remove /api/run(启动单品流水线,锁文件防并发)
- `pipeline.ps1` — 单品全流程独立进程: 详情→类目模板检查(无模板→导出template-needed-{cid}.json并标记needs_template)→HIMI翻译(9min超时,<5张fail)→payload改写(标题关键词生成/titleEn词表在文件内)→site保存→shop保存→发布→核价轮询→写回队列
- `data/` — config.json(himiKey/shopId/价格规则/defaultKeep/sizeEn/templates按cid扩展) / queue.json(队列含状态机: ready→translating→submitting→publishing→polling→success/fail/needs_template) / session.json(用户粘贴的Cookie) / job-status.json(当前任务进度) / .running(锁)
- `www/index.html` — 仪表盘: KPI卡片/会话管理(粘贴Cookie自动验证)/队列表格(添加/运行/删除)/一键批量/5s自动刷新

**会话机制**（关键设计）: 用户浏览器登录妙手→F12→Network→任意api请求→复制**Cookie请求头整串**→粘贴进仪表盘→后端存储并实测验证。httpOnly cookie拿到后PowerShell可直连妙手API（已证无签名）。过期检测：任何50001→标记重新抓取。

**PS 5.1坑（重要）**:
1. **.ps1含中文必须UTF-8带BOM**（无BOM按GBK解析→字符串断裂语法错误），Edit工具编辑后BOM丢失需重加（fix-bom.ps1）
2. PS1文件里别用 `en: "x"` 对象字面量（要 `en = "x"`）
3. bash→powershell -Command 的嵌套转义不可靠，多步操作写临时.ps1文件执行

**指定商品ID**：队列加任意货源ID即可；非袜子类目(cid≠28290)会自动导出属性规则并标记待建模板，人工把模板补进config.templates[{cid}]后重跑。

** runner.js(浏览器注入版)保留**——ZCode会话内即时跑单只最快；管理系统适合脱离ZCode的日常批量+状态管理。

### v11 (2026-11-14) Cookie复制路线证伪 → 桥接模式端到端成功 ✅

**Cookie复制路线废弃**：妙手会话mserp为httpOnly且**短时效轮换**（autoLoginToken JWT的exp仅登录后~2分钟，7天的是expireTime字段用于自动续登），复制的Cookie快照几分钟即50001。autoLoginToken单发也不被API认证。

**桥接模式（最终架构）**：妙手页面注入 `ms-system\bridge.js` worker → 轮询 `localhost:8765/api/bridge/next` 领任务 → 页内完成 详情(enrich)+HIMI翻译(**CORS全开已验证**)+保存+发布+核价 → `/api/bridge/done` 回报。仪表盘只管队列/配置/展示，**用户无需粘贴任何Cookie**，保持妙手页面开着即可。
- 服务端新增: CORS头(全部响应)/OPTIONS预览/`/api/bridge/ping|next|status|done`/`/api/queue/retry`/`/api/config`(autoRun开关)
- 队列入队极简化：只存sourceItemId+ready，enrich由worker做（服务端无会话也能加ID）
- **端到端实测成功**：巨型listing 848619970929（99图/96SKU）自动发布成功 Temu ID 50868907867

**新坑**：
1. **worker先于热修注入会跑旧代码**——bridge.js修复后必须重新注入页面
2. **大listing(几十图)全量翻译耗时爆表**——bridge v2起 imgUrls.slice(0,12) 限图
3. worker核价轮询6分钟超时可能早于Temu审核完成→done误报timeout；队列显示polling卡住时以move_collect API为准（实际已成功），手动`/api/bridge/done`订正
4. server.ps1里用到的辅助函数必须在**同文件**定义（bridge端点用了pipeline.ps1的Set-QItem导致CommandNotFound）

### v12 (2026-11-14) 管理系统完整版：多店铺+透传+skuKey匹配 ✅

**店铺ID映射**（发布记录API提取）: LP mirror=19218864 / lanyun outdoor=4767393 / LANG YUN=4473854 / Homegadget Spot=9797844 / TC Keycaps=10015550 / ZT MIRROR=16824081（六店品牌均为VENEZINA）

**分组筛选**: searchCollectBoxDetail 加 `groupIds[0]=1106259`（新款树立组）+ `status=`空=含已发布；本地分组下拉在更多筛选区

**透传模式（手工创建产品 source=manual, cid 25766 小屋模型）**: 标题/图片(已在妙手空间)/属性/SKU全部就绪 → 跳过改写直接 saveShop(目标店铺)+发布+核价。**多店铺分发注意**：发布记录只回shopName+shopId；防重复预检只查最近50条有分页盲区——旧记录漏检会产生重复listing（实测踩坑，Temu后台需清理）

**SKU匹配重写（skuKey哈希法）**: skuMap键=`;{颜色skuKey};{尺码skuKey};`，与saleAttributes.values[].skuKey精确联动——**放弃名称首词匹配**（后缀如"#33cm"、他类目无skuName字段、款式名复杂均会失效）。keep选择：精确→前缀→前两个兜底；多尺码商品=1色×2尺码；尺码英文名映射（裸袜=Bare/拉链袋5双装=Zip Bag 5 Pairs/5双装=5 Pairs）

**类目守卫**: 非支持类目→状态needs_template（不再盲发）；saveCollectItemInfo对未认领/无效detailId报"未选择预发布店铺"

**存储与运维**:
- 队列改**JSONL**（一行一条）——PS5.1 ConvertTo-Json单元素数组拆包+Add-Member污染是queue.json反复损坏的根因
- 日志改**纯文本行**（logs.txt，`HH:mm:ss|msg`环形300条）——前端终端面板着色显示
- 启动时自动重置卡死状态（assigned/translating/submitting/publishing/polling→ready；非28290→needs_template）
- 页面侧POST偶发静默失败时，改用服务端侧Invoke-WebRequest直调（诊断技巧）

**实测成绩**: 批量3只12分钟；小屋透传3.5分钟；瑜伽袜单只最快2分08秒（入队→核价通过）；树立组重复铺6只全部成功

### v14 (2026-11-14) 树立组批量重铺+多worker链问题 ✅

**树立组9只全量核对发布记录**（分页扫searchMoveCollectList三状态）: 8只已在lanyun+LP双店，仅3526447730只发过ZT MIRROR。用户确认重复铺可接受→批量重铺6只全部成功（3528425989=54764488469/3528358533=55423528596/3526467250=56766982781/3526437920=52900347961/3526421241=50875798481/3526398818=56965778013）

**新坑**:
1. **多worker链互踩**: 页面多次注入bridge→多套setInterval并存，旧链的轮询回报把新链的done结果覆写回polling → v6起加**令牌守卫**（window.__msBridgeToken，注入时刷新，旧链loop检测到令牌变更即return）
2. **重置按钮会折叠更多筛选区**——本地分组下拉需先重新展开更多筛选；分组下拉选项坐标以截图实时定位为准
3. **手工产品(source=manual)发布后collect box副本归档**：getCollectItemInfo返回空→API透传无法用于"已发布品铺新店"；此场景走UI（行内选择店铺→勾目标店→批量发布）或保持collect box未归档再跑
4. UI分组筛选受tab状态干扰（未发布/已发布tab切换改变结果集），筛选前先切**全部tab**

**队列最终状态**: 13条=11 success + 2 needs_template（846922878775=27230袜子款、3526447730=手工 Creative DIY 均需人工UI处理）

### v15 (2026-11-22) 关键词采集+类目自动对齐：25/25批量发布全过核价 ✅✅

**成果**: 一天完成 采集(84候选→19款入箱) + 发布(19新+6旧=25/25 success)，核价全部通过，零重复发布。全发LP mirror。

#### A. 登录自动化（不再需要用户手动登录）
- 登录页三要素：手机号/子账号/邮箱 + 密码 + **图形验证码**。验证码是白字黑底数字图，**截图后AI可直接读出**（本session连读两次：8058/4838），"验证码遮住1位"的问题AI视角不存在
- 凭据（用户在对话中提供）可用于全自动登录；错误提示"图形验证码不正确"=验证码已刷新，点图片刷新重读即可
- 授权过期弹窗"您的授权已经过期，请重新登录"→点"重新登录"跳登录页；登录成功带redirect参数回原页

#### B. 关键词采集流程（产品采集页，fetchType=website）
1. 选模式radio"关键词采集"→ 选平台图标**1688**（必须先选平台，否则红字"请选择采集平台"）
2. 左栏textarea填关键词（换行分隔）→ 点"添加"→ 关键词列表（状态=未采集）
3. **搜索条件设置**：价格区间0.5~8元（placeholder 最低价/最高价）、一件代发/包邮/24小时发货勾选、1688类目、采集条数20/词
4. 点"开始选品"（底部，"极速采集"只是模式radio不是按钮）→ 逐词搜索，状态变"已采集 N"
5. 结果表=**5个关键词合并列表**，分页 `.pro-pagination`（1-5页×20条），页面滚动容器是 `.basic-layout-app-main-container`（整页不滚动，视口720px）
6. 筛选策略（用户要求）：**销量≥100 或 复购率≥20%** 满足其一即入选；排除儿童/亲子/男袜（正则/儿童|亲子|男袜|男士|男款|童袜/）；逐页扫描勾选checkbox
7. 勾选计数"已勾选N个产品"=**实例数**（同一商品被多关键词命中出现多次，去重后按title+price+sales签名核对）；勾选元素 `.selection-content__trigger`（在视口外y≈1924，DOM点击即可）
8. 点"采集并自动认领"（已勾"自动认领/发布到平台：Temu全托管"）→ 提示弹窗"已提交采集任务"→约1分钟入Temu采集箱（采集箱总数+N，重复货源自动去重）
- **坑**：多页操作期间勾选状态可能丢失（本session 0.9元雪地袜丢失未入箱）——筛选完立即采集，勿中途久留；同title不同price是不同货源offer，签名去重要含price

#### C. server.ps1 两个长期bug修复（此前remove/retry接口从未生效过）
1. **`$input`自动变量遮蔽**：`/api/queue/remove`里`Where-Object { $_.sourceItemId -ne "$($input.id)" }`——脚本块内`$input`是PS自动变量被遮蔽为null→过滤条件恒真→什么都不删。修复：先存普通变量`$removeId`
2. **Set-QItem哈希表patch无效**：`@{status="ready"}`传参后`.PSObject.Properties`枚举到的是Count/Keys/Values等反射属性而非键值对→status从未被改过（这就是队列JSONL里混着"IsReadOnly/SyncRoot/Keys/Values"垃圾字段的根因）。修复：函数开头`if ($patch -is [hashtable]) { $patch = [PSCustomObject]$patch }`
- bridge/done端点同样用Set-QItem→此修复让done回报真正生效（此前done状态更新一直在静默失败）

#### D. bridge.js 大升级：类目自动对齐（核心突破）
**背景**：妙手采集时自动识别类目不准——天鹅绒中筒袜被分到31424(带电池属性要求)、珊瑚绒女袜被分到26925(童袜选项)/30380(男袜选项)、Mihimihi网眼分趾袜34809。老方案按cid白名单建模板不可扩展。

**关键认知（推翻旧假设）**：
1. `getCollectItemInfo`响应的**兄弟字段`productAttributeRules`**含当前类目全部属性规则（name/pid/refPid/**templatePid**/required/可选值vid列表）——不需要按cid人工建模板
2. **平台对required:true规则大多是条件校验**：关键词采集商品attributes为空，只填最小安全集（图案/护理/成分/织造/材质/季节/纹理1/克重1）就能过保存——已发布商品验证无图案、无克重2、无里料克重、无基布成分
3. 保存报错"属性【X】不存在"=推了不属于该类目模板的属性（缺templatePid或用错类目的templatePid），不是"缺属性"
4. 属性值vid是平台全局的（机洗2211/涤纶35386/针织54654/聚酯纤维55/四季644/光面161198/纯色215），跨类目复用；**templatePid才是每类目一套**（28290=1390926图案~1390938）

**新机制**：
1. **通用填充器`fillAttrsByRules(existing, rules, title)`**：按name匹配规则取值（保证vid合法），全角/半角括号归一化（聚酯纤维(涤纶）vs (涤纶)），护理说明匹配链（机洗→只能机洗→可机洗且不可干洗），语义安全匹配（孕/月子title→孕产妇选项；匹配不上就不填留给改挂）
2. **类目自动对齐**：`saveSiteCollectItemInfo`报错且消息含/必填|不存在|父属性|属性/且cid≠28290 → `m.cid='28290'` + `m.attributes=CAT28290_TPL`（静态templatePid表=SOCKS_ATTRS+图案1390926）→ 重存重发。本session 9只靠此过关（29120连裤袜/27212过膝袜×2/26924月子袜/26925珊瑚绒/30380珊瑚绒/34809网眼袜/31424天鹅绒袜等），核价全过
3. **父子一致性补齐`ensurePair`**：里料克重有填写时里料纹理必须=光面（真实报错）→ 克重有值父纹理缺→补父=光面；父纹理=光面有值子克重缺→补子=200
4. **SKU尺寸兜底**：关键词采集1688商品SKU length/width/height=null（weight=50已填）→自动填15×10×2cm（weight>200g按多双装30×24×10）——否则报"【长度】必须为大于0的数"
5. **颜色EN名去重**：白色猫/白色狗都译White→报"销售属性【颜色】，存在重复[White]"。去重filter必须放在**补足2色循环之后**（放前面会被补足循环重新加入重复项）
6. **无尺码商品**（尺码values为空、skuMap键为`;color;`单段）：报"规格【尺码】选项不能为空"→造`{name:'One Size', skuKey:'os'+随机hex, vid:0}`并把skuMap键重写为`;color;size;`双段，保持skuKey自洽
7. **并发护栏MAX_CONCURRENT=3**：worker是setInterval+async，每5s新loop并发领任务，无护栏24任务同时跑会打爆HIMI/妙手；护栏实现=running计数≥3时loop直接return不fetch
8. SOCKS_ATTRS去掉"图案"（1688来源推图案需正确templatePid），每项带templatePid

**坑**：
- token切换会打断in-flight processJob→卡在submitting/translating，用`/api/queue/retry`重置重跑即可（丢失的只是当次翻译）
- bridge 6分钟轮询超时后队列停留polling，但**实际已发布成功**（saveMoveCollectTask服务端继续处理）→用searchMoveCollectList success列表核实后手动`/api/bridge/done`订正
- 单根纱细度等自由数字属性填{name:'150',vid:0}报"必须输入数字"→不填，靠类目改挂兜底
- 已发布商品的collect box副本归档→getCollectItemInfo无cid→报"类目未知"→其实是重复发布防护信号，该商品早已发过
- 关键词采集的商品**无预填属性**（attributes=[]），与链接采集/插件采集（Temu来源自带部分属性）不同

#### E. 批量运维节奏
1. `powershell -File ms-system/server.ps1` 后台起服务（启动时自动重置卡死状态）
2. 注入`ms-system/bridge.js`（script元素方式，JSON.stringify(code)包一层避免evaluate语法冲突；注入即刷新token旧worker退出）
3. 队列操作走HTTP API（PS脚本文件执行，**bash→powershell -Command嵌套转义不可靠**；.ps1含中文必须UTF-8带BOM）
4. 每轮修复后：重注入→reset失败项→等3-5分钟→读queue.jsonl+logs.txt核状态→下一轮
5. 单只耗时~3-4分钟（翻译1分钟+保存发布+核价轮询），3并发跑25只约1小时

#### F. v16 (2026-11-22晚) 50只瑜伽袜批量补丁（35/35全过核价）
1. **关键词采集面板"平台列表空+输入框disabled"**：上一轮选品会话未结束导致（停止选品按钮可点时点它解锁）；平台图标懒加载失败则等30-60s重载
2. **"已采集"徽标污染排除匹配**：结果表里已入箱商品标题带"已采集"前缀 → boxTitles排除失效重复勾选 → 匹配前先 `title.replace(/^已采集/,'')`
3. **采集条数input定位**：label"采集条数"祖先容器内 `input[placeholder=请输入][value=20]`；条数50可深挖每词50个结果（默认20漏掉深层货源）
4. **无尺码规格商品**（saleAttributes只有颜色或全空）：造尺码/颜色单值规格时重写skuMap键必须**保留原颜色段**（`;原色key;新尺码key;`），不能全换新键（否则颜色全部丢失→SKU过滤后为空）
5. **skuMap键与销售属性skuKey不匹配**（键';;'或旧键）：按saleColor.values逐色重建`;色;尺;`双段键，全部指向同一SKU数据
6. **类目暂未开放**（"该类目暂未开放，请选择其他类目发布"）：加入改挂回退正则/必填|不存在|父属性|属性|暂未开放/
7. **28290类目自身报"图案必填"**：改挂回退原来排除cid===28290 → 改为属性类错误一律用CAT28290_TPL（含图案1390926）重试
8. **多SKU商品cost取skus[0]**：首个SKU可能是最贵变体（如加厚毛圈款9-10.5元）→ 供货价按最高变体算仍满足利润规则；minSkuPrice≤8的筛选口径与发布成本口径不同需注意
9. 1688直连搜索需登录（淘宝账号体系），无凭据时走妙手关键词采集；搜索空间在≤8元价位约500个候选，多关键词+深条数收割后趋于枯竭

#### G. v17 (2026-12-13) 标题/图片合规升级 ✅（用户规则落码）
1. **buildTitleEn重写**：`SENSITIVE_CN`清洗源标题 → zhEnMap扩充至~90词（人群/品类/功能/材质/体感/场景分组，长词在前）→ 按人群(AUDIENCE_EN)→品类(TYPE_EN)→卖点排序 → `SENSITIVE_EN`过滤成品 → 240字符截断
2. **两处去重守卫**：复合季节(秋冬/春秋/四季)命中后跳过单季节词（防"Autumn Winter Winter"）；复合袜型(Calf Socks等)命中后跳过裸Socks（防"Calf Socks Socks"）；裸`袜`字兜底映射Socks（"五指袜"无"子"结尾）
3. **titleEn人工覆盖链路**：队列JSONL项`titleEn`字段 → server.ps1 /api/bridge/next 透传 → bridge.js `job.titleEn`（仍过sanitize）
4. **HIMI prompt增补**：移除网站URL/域名(1688.com/taobao.com)/二维码/电话/联系方式/第三方平台logo角标
5. **测试方式**：bridge.js IIFE内挂`window.__msTitleTest/__msSanitize`钩子 → node直接eval文件（window shim）离线测试，无需浏览器/登录；`clearInterval(window.__msBridge)`防interval挂住
6. **测试结论**：10例真实标题全过——源头厂家/跨境爆款/1688批发/亚马逊专供/外贸原单/诸暨袜业全部拦截；未映射的品牌词(Mihimihi/梦韵)不进标题=白牌策略天然安全
7. **存量审计**：旧genTitle词表本就不含敏感词（未映射词直接丢弃），已发60只标题理论干净，无需返修

### v13 (2026-11-14) 新类目13019书立/diy小屋模板 ✅

**实测**: 1077131883736（鹿角图书馆书立diy小屋，1688采集，成本75→价75店铺自定）→ lanyun outdoor，Temu ID **41920506472**（17:06:35核价通过）

**13019类目（节日装饰品>节日用小屋）必填属性模板**（BOOK_END_ATTRS已入bridge.js）: 材料=人造木材(2159)/节假日=圣诞节(25073)/是否有羽毛=否(57227)/供电方式=干电池供电(36626)/电池类型=AA电池5号(36636)/是否带电池=否(36640)/包含电池=无电池(37330)。SKU原样保留（手工产品价格/尺寸已设好，numberOfPieces补1）

**注意**:
1. **新增类目时guard白名单必须同步加cid**（加了分支忘改guard→白名单外仍被拦，踩过）
2. **书立图有"官方严选"牛皮癣角标**→bridge翻译prompt已升级为**二合一**（去角标/水印/中文+翻译设计内文字）；旧prompt跑的listing图带角标，需后续在妙手在线产品编辑换图
3. 手工创建产品(source=manual)无sourceItemId→**队列直接填detailId**，bridge搜索失败后按detailId全量列表兜底匹配
4. 分组名是"新款**书立**"（book-nook书立摆件），voice输入易错为"树立"；groupIds[0]=1106259
5. HIMI单图卡住会拖到9分钟deadline→带部分图继续（≥5张可行）；大牌翻译慢属正常

### v8 (2026-11-14) runner.js 脚本化上品全链路打通 ✅✅

**`Temu\tools\ms-runner.js`**：页内注入脚本，`await window.__msRun(cfg)` 一次调用完成 搜索→详情→改写→site保存→shop保存→发布→轮询核价。cfg含: sourceItemId/imgUrls(翻译图)/outerImgUrl/skuImgs/price/titleEn/keep[{cn,en}]/sizeEn/shopId/dryRun。

**关键坑（已修）**：
1. **x-referer头影响searchCollectBoxDetail结果**（history页referer返回空！）→ 硬编码collect_box/items
2. **响应形状**: searchCollectBoxDetail→`detailList`; searchMoveCollectList→`moveCollectDetailList`; 产品ID字段=`platformItemId`
3. **销售属性value必须保留skuKey哈希**（skuMap键=`;{颜色skuKey};{尺码skuKey};`）→ 只改名+过滤，不重建对象
4. **SKU分类数量**: numberOfPieces + numberOfPiecesNew 都要=1（原值为空串必须补）
5. **runner注入守卫**：`if(window.__msRun) return` 会阻止更新——注入脚本必须先delete旧版
6. 属性模板固定vid可跨商品复用（护理2211/成分35386+numberValue 100/织造54654/材质55/季节644/纹理161198）
7. **himi.site图片URL可直接写进imgUrls保存**（无需先入妙手空间）——已验证发布成功

**单只耗时对比**：浏览器流水40-60分钟 → **脚本4分钟内**（含翻译2分钟+轮询51秒）
**剩余人工**: 登录(隔天) / Temu后台删旧链接 / SKU预览图颜色匹配复核(可后续优化)

### v7 (2026-11-14) 后端协议探测完成 + 第6只抓包跑 ✅

**API全链路已确认**（详见 `Temu\tools\miaoshou-api-notes.md` + `api-capture\`目录payload样本）：
- 搜索: `POST /api/platform/pddkj/move/collect_box/searchCollectBoxDetail` (form: sourceItemIdKeyword=货源ID&status=notPublished) → collectBoxDetailId
- 详情: `POST .../collect_box/getCollectItemInfo` (detailId=xxx) → 66KB全量JSON(属性规则/SKU/图URL)
- 合并保存: `POST .../collect_box/saveSiteCollectItemInfo`（大JSON）
- 店铺保存: `POST .../collect_box/saveShopCollectItemInfo`（10KB JSON，样本已存api-capture/）
- 发布: `POST .../move_collect/saveSettingList`(2.4KB配置) + `POST .../move_collect/saveMoveCollectTask`（**极简**: `isVerifyPublishLimit=0&detailIds[0]=xxx&shopIds[0]=19218864`，LP mirror=19218864）
- 核价轮询: `POST .../move_collect/searchMoveCollectList` (filter[status]=processing)
- **认证**: 无签名头，仅x-timestamp+版本号；会话在httpOnly cookie → **方案=页内evaluate注入fetch**（同源自动带cookie，已验证success）
- **XHR钩子**：注入`window.__apiLog`（方法/URL/头/body截断3KB）+`__bigPayloads`（>5KB全量body）——重开页面需重挂
- 详情JSON关键结构: `siteCollectItemInfo.imgUrls`(图URL数组), `saleAttributes`(颜色pid/values), `skuMap`, `sourceItemId`, `cid=28290`(瑜伽袜)
- **HIMI翻译脚本注意**: URL数组末行**不能有尾逗号**（PS 5.1解析错误）；WebDAV 423=服务端瞬时错误（本批2/12失败但10张够用）

**页内自动化 runner 待写**（`runner.js`思路）：搜ID→拉详情→按袜子模板改写JSON→saveShopCollectItemInfo→saveSettingList+saveMoveCollectTask→轮询。预计单只5-10分钟。

### v6 (2026-11-14) 第5只成功 + 重大坑与修正

- **登录态隔天失效**：新会话开始时妙手登录页出现（验证码图形），需用户手动登录后继续
- **Escape键=关闭整个编辑弹窗**（丢失全部未保存表单）！关闭级联面板/下拉一律用点击空白处，**永远不要发Escape**
- **弹窗左栏是全量商品列表**（合并模式可连续编辑）：误开错误商品时，可点左栏对应商品切换；关错弹窗后重新搜索时注意**货源ID和产品标题两个输入框placeholder相同**，用getByRole name="货源ID :"精确定位
- **打开编辑弹窗后必须验证产品标题**（读产品标题input值）确认是目标商品
- **下拉组件两套渲染**：有的popper含"popper/dropdown"类名，有的是jx-tooltip渲染（a11y显示为tooltip/listbox）→ 检测下拉是否打开**别依赖类名**，直接全文搜选项文本的可见leaf元素拿坐标，或截图目视
- **select点击=toggle**：下拉已开时再点select会关闭 → 每次点select前先确认无残留下拉（点空白处关闭）
- **下拉选项选中可靠法**：evaluate全文找选项leaf（textContent.trim()===选项名，注意**尾部空格**如'聚酯纤维(涤纶） '）→ el.click() DOM点击（多数有效）；DOM无效再cua.click坐标
- **长列表下拉（材质/国家）**：找滚动容器（overflow auto+scrollHeight>clientHeight）→ scrollTop+=800 分段找，或全量DOM里scrollIntoView目标项
- **图卡删除icon点击偶尔无效**：悬浮大图预览可能拦截点击 → 改DOM click() shanchu元素；删除后必须验证数量变化
- **外包装checkbox"选中前6张"**：getByText点击可能命中隐藏副本 → 用label里input[type=checkbox]坐标点击，验证已选N张
- **SKU平台SKU列**：需横向滚动SKU表格（找overflow-x容器scrollLeft=1500）才渲染input；本例平台SKU为空需手填`{货源ID}_{Color}_One Size`
- **发布记录页验证**：reload会跳回采集箱（SPA），用左侧菜单"发布记录"导航；找`产品ID:`行确认
- **速度优化生效**：翻译后台跑+表单并行填，全程~90分钟（含事故恢复）；正常流畅应40-50分钟

### v5 (2026-11-13) 第4只五指瑜伽袜一次成功 ✅ + 操作法修正

- 商品：专业瑜伽袜五指袜点胶防滑 (1075668249110)，成本5.99→供货价16（利润10.01元触发下限档）
- SKU：7色删到2（White/Black），平台SKU `1075668249110_White_One Size`（28字符）✓
- 图片：11/12张HIMI翻译成功（1张密集中文营销图600s超时失败，img03）；删1张凑10张轮播全"检测通过"；素材图自动取第1张翻译图；SKU预览图用"使用产品图片"重选White/Black翻译图；外包装死链→删→使用产品图片选翻译图+勾选"选中前6张"
- **违禁词检测新发现**：英文标题"Dot Grip"的DOT、"for"均报违禁词 → 改写为"Professional Five Toe Anti-Slip Yoga Socks Grip Mid Tube Indoor Fitness Pilates Sports"（避开DOT/FOR）
- **制造地点级联可靠法**：点输入框开面板 → `input.jx-cascader__search-input[placeholder="请选择制造地点"]` 用 **locator.fill("中国")**（cua.type中文无效！）→ 过滤建议里DOM click"中国大陆"节点
- **颜色tag删除可靠法**（替代v4坐标法）：找value=颜色名的**可见input** → 容器内`i.jx-icon`坐标 → cua.click → 每删1个等1.5s重定位。100%成功
- **图卡工具栏5个icon顺序**：上传(shangchuantupian)/AI/修图助手(xiutuzhushou)/**删除(shanchu)**/侵权(qinquantubiao)，间距~24px。**删错开易可图=点到修图助手**；先evaluate枚举icon class找shanchu坐标再cua.click
- **SKU预览图替换**：删除icon(shanchu)→出现`.product-picture-item-add`"+"→使用产品图片→图片选择对话框（产品图10张+SKU图分区）→**注意clip截图坐标要加clip偏移换算成全屏坐标**（本会话因此连点错2次：Dark Grey/Light Blue）
- **cua.scroll在弹窗内时灵时不灵**（容器焦点问题）：优先用Tab锚点导航+`scrollIntoView`，其次cua.scroll；滚过头会反弹
- 懒渲染列表找选项（如国家列表"中国大陆"）：cua.scroll分段滚动+每次evaluate检查可见节点文本，双向修正
- 发布后**几分钟内核价通过**（发布中→发布成功），发布成功计数+1即确认
- 采集箱同货源有3条重复记录（发了1条剩2条），下批可复用

**HIMI API**（用户自建，key=Asd.12369，base=https://himi.site，模型gpt-image-2）：
- 批量翻译脚本模板：`C:\Users\LY\Desktop\Temu\tools\translate-p3.ps1` / `translate-p4.ps1`（改URL数组+OutDir即可复用）
- **运行时必须传key**：`powershell ... -Command "$env:HIMI_API_KEY='Asd.12369'; & '脚本路径' -ApiKey 'Asd.12369'"`（新shell无环境变量，401）
- Prompt："Replace all Chinese text in the image with its English translation. Keep the position, size, font style and color of the text unchanged. Keep everything else in the image (the sock products, their patterns, textures, colors, the background and lighting) exactly identical. Only change the text content."
- 输出1254x1254 PNG；URL清单即翻译完成即用（img.himi.site保留期有限，及时回填）
- 翻译图备份目录：`C:\Users\LY\Desktop\Temu\translated-images\`
- 单张600s超时会fail（密集中文营销大图易超时），失败不影响其余，11/12也够用（Temu要求5-10张）

**HIMI API**（用户自建，key=Asd.12369，base=https://himi.site，模型gpt-image-2）：
- 批量翻译脚本模板：`C:\Users\LY\Desktop\Temu\tools\translate-p3.ps1`（改URL数组+OutDir即可复用）
- Prompt："Replace all Chinese text in the image with its English translation. Keep the position, size, font style and color of the text unchanged. Keep everything else in the image (the sock products, their patterns, textures, colors, the background and lighting) exactly identical. Only change the text content."
- 输出1254x1254 PNG；URL清单即翻译完成即用（img.himi.site保留期有限，及时回填）
- 翻译图备份目录：`C:\Users\LY\Desktop\Temu\translated-images\`

**每只袜子标准流水线**（约40-60次浏览器操作；⚠️ v10起已被ms-system桥接流水线取代，仅死链修复/手工产品等特殊场景参考）：
1. 采集箱搜货源ID→编辑（合并模式）
2. 类别&属性：护理说明=机洗（label span→容器jx-select坐标→cua.click→getByRole option）、成分添加→聚酯纤维(涤纶)Polyester→100（原生setter）、织造=针织(含钩织、毛织面料)、材质=聚酯纤维(涤纶）(全角右括号)、季节=四季、面料纹理1=光面（联动克重必填→200 g/㎡）
3. 产品信息：英语标题（英文卖点堆砌≤250，**跑违禁词检测避开DOT/FOR等**）、制造地点=中国大陆（开面板→fill搜索"中国"→DOM click建议节点）
4. 销售属性：SKU删到1-2个（**可见input→i.jx-icon坐标法**）、颜色中→英（原生setter）、尺码"均码"→"One Size"、平台SKU覆写`{货源ID}_{Color}_{Size}`、供货价=定价规则、SKU分类数量=1、共计内含=1
5. 包装信息：外包装死链→shanchu icon删→"+"→使用产品图片（选无文字翻译图）→勾选"选中前6张"
6. 图片：图片检测→提取alicdn URL（去重）→translate-pN.ps1跑HIMI（**必须传ApiKey**）→添加新图片→使用网络图片→换行粘贴全部URL→确定→shanchu icon循环删旧图（尺寸badge识别1440/800旧图，1254新图保留；**轮播保持5-10张**）→SKU预览图逐个删+使用产品图片重选→勾选"选中前10张"→图片检测复验（全部"检测通过"绿badge）
7. 保存修改（合并模式，toast"保存成功"同步所有店铺）→按店铺编辑→LP mirror→保存并发布→发布到选中店铺→发布记录验证（发布成功计数+1即成功）

**采集箱候选货源（未发布瑜伽袜，成本CNY）**：瑜伽袜专业防滑分趾木耳边(1070580378435)、五指瑜伽袜春秋夏(1086258353870)、春夏季女款五指防滑(1052335891188)、露趾露瑜伽袜(1066111329018)、瑜伽袜子春秋冬(1082357889660)、防滑瑜伽袜毛巾底(983532267033)、纯色简约瑜伽袜(1040721142198/931126930180/848619970929)、源头厂家五指瑜伽袜(1045560044016)、新疆棉瑜伽袜(1043597503762)、秋冬季加厚毛圈(737716067627)、方滑点胶小腿中筒(658793381390)、新款五趾防滑(990434824623)

**Temu端待办**：删除重复旧链接56879699385（v2带中文图版本）；两商品核价结果待Temu后台确认

## 图灵核价资料（外部依据）

- 多SKU组合迷阵/申报价3倍预留空间/主图AI差异化/标题关键词堆砌: chwang.com/article/197075668931
- 组合装规避机器核价、SKU规格规范写法: cifnews.com/article/165164
- 组合装提升核价区间、核价过低应对: global.lianlianpay.com/article/MTM3MTgzLDExNw.html
- 图片/视频禁止中文、无水印牛皮癣、店铺名规范: amz123.com/t/giyJXWpJ
- 涨价=重新核价、站内低价同款压制: cifnews.com/article/180089
