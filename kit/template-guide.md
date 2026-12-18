# 欧美产品日报 · 模板说明（数据格式 v1 · 12-07 起每张卡加产品类型 type · 12-14 起加第 5 组 P「专利到期」）

日报总页面是一个固定的多文件 artifact，样式只在 `index.html` 里。每天只产出**当天的数据文件和图片**，不写 HTML、不写 CSS、不碰 `index.html`。

## 总页面的文件结构

```
index.html                     固定渲染器（样式 + 脚本），每天不改
issues.json                    期目录：每期日期、标题、3 条要点标签、产品数；archives 放更早总页面的链接（每天更新）
issues/YYYY-MM-DD/data.json    当天数据（每天新增）
issues/YYYY-MM-DD/img/*.jpg    当天图片，宽 ≤600px 的 JPEG（每天新增）
kit/template-guide.md          本说明
kit/build_issue.py             可选辅助脚本：校验 + 处理图片 + 生成发布文件清单
kit/sample-issue.json          一份填好的示例（12-07 那期）
```

页面打开时是「总览」：汇总所有期的产品，可按 **日期**（近 7 天 / 近 30 天 / 全部 / 某一期）、**产品类型**（下方固定品类表）、**选品分组**（A–D，外加「经典仍亮眼」）叠加筛选，并可按日期、品类或分组排列。地址末尾加 `#YYYY-MM-DD`（例如 `#2026-12-08`）直接打开那一期的「单期」视图，单期里同样可以按产品类型和选品分组筛选。

筛选全部来自每张卡的 `type`、所在分组和 `classic` 字段，所以这三项必须填准；页面本身每天不用改。

## 产品类型（固定品类表）

每张产品卡的 `type` 从下表选**一个**英文键（只能用这些，不要自造新类）：

| type | 页面显示 | 放什么 |
|---|---|---|
| kitchen | 厨房烹饪 | 锅具、刀具、厨房小电器、备餐和烹饪工具、保鲜盒 |
| drinkware | 杯壶饮具 | 水杯、保温杯、水壶、酒具、杯具配件 |
| storage | 收纳整理 | 收纳盒/袋、压缩袋、挂架、整理系统 |
| cleaning | 清洁工具 | 拖把、刷子、除尘、洗涤辅助工具 |
| home | 家居生活 | 灯、香氛、家纺小件、浴室和日常家居用品 |
| desk | 文具办公 | 文具、桌面用品、笔记本、办公和学习用品 |
| tools | 五金工具/EDC | 手工具、五金、随身工具、工具收纳垫 |
| tech | 数码配件 | 线材、充电、支架、手机/电脑周边 |
| pets | 宠物用品 | 宠物碗、玩具、牵引、护理 |
| outdoor | 户外与出行 | 露营、骑行、旅行、车载用品 |
| care | 个人护理 | 梳理、口腔、美容工具（不含药品和化学品） |
| play | 玩具解压/益智 | 解压玩具、桌游、益智和创意玩具 |

拿不准时按「买家在哪个货架上找它」来选；一张卡只填一个。

## 每天怎么做

1. 从总页面读出 `issues.json`（和本说明、`kit/sample-issue.json`）。
2. 按下面「取图流程」给每张卡拿到真实产品图。把图缩到宽 600px 以内、转 JPEG 质量 75，存成 `issues/<日期>/img/<短名>.jpg`（短名只用小写字母、数字和连字符，例如 `a1-yipetor.jpg`）。同一张图在产品卡和设计趋势里共用一个文件。
3. 按下面的结构写 `issues/<日期>/data.json`，图片对象用 `"file": "img/<短名>.jpg"` 指向上一步的文件，并加 `"inline"` 内嵌备份图（宽 ≤480、JPEG 质量 62 的 `data:image/jpeg;base64,…`）。页面在图片文件加载失败时直接显示这张备份图。
4. 在 `issues.json` 的 `issues` 列表里加一项（同日期已存在就替换），按日期从新到旧排：
   `{"date": "2026-12-08", "headline": "", "labels": ["要点1标签", "要点2标签", "要点3标签"], "products": 9, "thumb": "issues/2026-12-08/img/<第一张产品图>.jpg"}`
   其余字段（`title`、`archives`）原样保留。
5. 按文末「发布前自查」逐条核对，其中「查图闸门」不过就不能发布。
6. 用 `publish_files` 以 patch 方式发布到总页面（同一个 slug、带 base_version），只发 `issues.json`、`issues/<日期>/data.json` 和 `issues/<日期>/img/` 下的图片。

`kit/build_issue.py` 是推荐的辅助脚本：草稿里图片写本地路径 `src`，它会缩图、生成 `inline` 备份图、更新 `issues.json`，并执行查图闸门（缺图、图太小、纯色或过暗的图一律拦下，不写出任何文件）。不运行它也可以手工完成，但闸门的每一条都要手工核对。

## P 组「专利到期」（12-14 起，用户要求）

每期在 A–D 四组之后加第 5 组 `"key": "P"`，页面上单独成一节「专利到期」（排在「热门 / 新兴产品」后面）。没有 P 组的往期照常显示。

- **入选口径**：美国专利（发明或外观）**已到期不超过 12 个月，或 3 个月内到期**（以当期日期算，build_issue.py 会检查）；而且专利对应的产品**现在仍在卖、有亮点**，产品类型和排除标准跟其他组完全一样（日常生活工作学习用品、≤$200、≤20kg、无服装/食品/药品/医疗/化学/枪支配件/节日品/数字产品等）。专利只是线索，卡片必须落到真实品牌、真实在售产品、真实热度。
- **数量**：每期 0–5 个，宁缺毋滥；已到期和将到期的都可以，用户 12-14 说近期已到期的同样要；没有就在 `none` 里写「今日无」和原因（例如查了哪些品牌、为什么都不合格）。
- **核对**：专利状态必须亲自在 Google Patents 专利页（浏览器打开）核对：Status、Anticipated expiration（已含期限调整）、Legal events 里的年费记录。发明专利第 4、8、12 年年费没缴会提前失效（Google 显示 Expired - Fee Related），这时 status 写「未缴年费提前失效」，expiry 写失效日期。外观专利：2015-05-13 前申请的保护 14 年（从授权日算），之后的 15 年，不用缴年费。
- **仍挡着的专利**：在专利页的「Cited by」「Similar documents」「Worldwide applications」里看同一权利人后来的改进专利、外观专利、海外同族；名字是否注册商标也要提。查不到也写明查过哪里。
- **图片**：先用原版商品图（同取图流程）。确实找不到商品图时，可以用专利附图：在 Google Patents 专利页打开附图大图截图，`href` 写专利页地址，`caption` 写「专利号 附图 · Google Patents」，`via` 写 **「专利附图」**（build_issue.py 只在 P 组、且 via 含「专利附图」时放宽白底线稿的纯色检查）。
- **免责**：页面上已注明「仅作选品线索，不是法律意见」；`risk` 里提醒正式开发前请专利律师做侵权排查。

P 组卡片在普通卡片字段之外多一个 `patent`：

```jsonc
"patent": {
  "numbers": [{"no": "US7913591B2", "kind": "发明", "url": "https://patents.google.com/patent/US7913591B2/en"}],  // kind：发明 / 外观；可多个
  "owner": "Leatherman Tool Group, Inc.",          // 当前权利人
  "expiry": "2027-01-10",                          // 到期日（或提前失效日）YYYY-MM-DD，必须在窗口内
  "status": "将到期",                               // 将到期 / 已到期 / 未缴年费提前失效
  "expiry_note": "2007-01-10 申请，没有期限调整；年费已缴满。",   // 可选
  "covers": "保护的是什么结构（用大白话）",
  "remaining": "仍挡着的专利、商标、海外同族；查不到也写明查过哪里",
  "checked": "12 月 14 日在 Google Patents 核对：状态 Active，预计到期 2027-01-10，年费记录完整。"
}
```

查找方法（按效果排序）：
1. **Google Patents 检索（浏览器）**：`https://patents.google.com/?assignee=品牌A,品牌B&country=US&after=priority:YYYYMMDD&before=priority:YYYYMMDD&type=PATENT&status=GRANT&num=100&sort=old`。发明专利到期≈最早美国非临时申请日 + 20 年（+期限调整），所以要找窗口内到期的，就把申请/优先权日期设在约 19 年 9 个月到 21 年前之间（有期限调整的专利会晚到期，所以稍往近处多放一点）；外观专利用授权日（14 年期的外观专利，授权日在约 15 年前到 13 年 9 个月前之间的落在窗口内）。assignee 用逗号隔开即「或」。连续查询太快会被 Google 暂时拦下，每次查询之间隔一会儿。
2. **Google Patents 专利页（浏览器）**：逐条看 Status、Anticipated expiration、Legal events 年费记录、Cited by。WebFetch 读到的是缓存副本，只能用来读正文，状态必须用浏览器看实时页面。
3. **品牌的「虚拟专利标注」页**（virtual patent marking，例如品牌官网 /patents 页）：直接列出某个产品用了哪些专利号，是把专利对到产品上的最快办法。
4. **Justia Patents 权利人列表**（patents.justia.com/assignee/…）：按权利人列出专利号、申请和授权日，WebFetch 可读。
- 不能用：Lens.org（浏览器 403）；USPTO Patent Public Search（即将要求登录 USPTO 账户）；用 curl 直连 patents.google.com（网络代理拒绝）。

## 取图流程（每张卡都要走完，直到拿到图）

目标：每张卡至少 1 张**能显示、确实是这个产品**的图；`href` 记录这张图是从哪个页面拿的，页面上图片旁的「来源」按钮打开它（点图片本身是打开这个产品的卡片）。

按顺序试，前一步拿到合格图就停：

1. **来源页的主图**：用 WebFetch 读来源页，取 `og:image` 或页面里的产品主图地址；在浏览器里直接打开这个图片地址并截图，裁掉四周空白。（网络代理会拦 curl 下载，不要再试 curl。）
2. **品牌官网或正规零售商的同款商品页**：来源是聚合站、榜单、文章或纯文字页（如 Cool Tools、TrendHunter、FastMoss 榜单、NBC Select）时，按品牌名 + 产品名搜同款商品页：品牌官网、Shopify 店、TikTok Shop 商品页（`shop.tiktok.com/us/pdp/…`，无需登录）、Target、Walmart、Costco、IKEA、REI 等。先试第 1 步的方法取主图。
3. **浏览器截商品图区域**：图片地址打不开或很小时，在浏览器里打开商品页，先关掉 cookie 横幅、登录弹窗、促销弹窗，再只截商品主图那块区域（不要整页截图），去掉轮播箭头。
4. **其他公开页面**：媒体报道、众筹页、展会报道里的实拍图（要确认是同一款）。
5. 都拿不到：**换掉这个产品**，不要发布无图卡。

不用的图：Amazon 镜像站（原样复制 Amazon 页面的站）、AI 生成图（来源标注 AI 生成的也不用）、同品类别家产品图、只有 logo 或文字的图、被弹窗或遮罩盖住的图、看不清产品的拼图。

合格标准：长边 ≥400px、短边 ≥200px；不是一片纯色或整体过暗；肉眼确认是这款产品本身。FastMoss 列表缩略图通常只有 223px，不合格，要去 TikTok Shop 商品页取大图。

## 文字格式

所有文字字段都是纯文本，支持两种标记：
- `**加粗**`
- `[链接文字](https://完整地址)`（只接受 https 地址）
- 换行 `\n` 表示另起一行，空一行 `\n\n` 表示另起一段

不要写 HTML 标签，写了也会被原样显示成文字。

## 草稿 JSON 结构

```jsonc
{
  "schema": 1,
  "date": "2026-12-08",                 // 台北日期，必填
  "headline": "一句话总结本期（可选，会显示在日期旁）",
  "intro": "可选的一两句导语（点图片是打开产品卡片，不要写成「点图片打开来源」）",
  "highlights": [                      // 今日要点，正好 3 条
    {"label": "宠物益智冲榜", "text": "Yipetor 滚球慢食碗 TikTok Shop 7 天约 9.6K 件。"}
  ],
  "trends": [                          // 产品趋势，3–5 条
    {
      "title": "磁铁当固定和工具",
      "text": "正文，可多段。",
      "bars": [                        // 可选：小条形图，pct 为 0–100 的条长
        {"label": "Shark EveryMess", "value": "+646%", "pct": 65}
      ],
      "sources": [{"name": "TokConnect", "url": "https://..."}],   // 可选
      "note": "可选：数据口径说明"
    }
  ],
  "groups": [                          // 必须 5 组，顺序 A、B、C、D、P（P 专利到期，见上文）
    {
      "key": "A",                      // A 电商热卖 / B 买家购买与口碑 / C 众筹与新品首发 / D 设计媒体新品 / P 专利到期
      "intro": "可选：这一组的说明",
      "none": "今日无。原因……",          // 这一组没有产品时必填，有产品时省略
      "cards": [
        {
          "name": "Yipetor 内置滚球慢食狗碗",
          "type": "pets",              // 必填：固定品类表里的一个英文键，总览和单期都按它筛选
          "category": "宠物用品",        // 更细的品类说明，自由写
          "price": "约 $12",
          "classic": false,            // 经典老产品填 true，页面显示「经典仍亮眼」
          "retail": "已上架 Amazon",     // C 组必填：是否已上架零售（例如“仅众筹，未上架零售”）
          "images": [                  // 至少 1 张；第一张是主图
            {
              "file": "img/a1-yipetor.jpg",                 // 相对 issues/<日期>/ 的图片路径（用 build_issue.py 时改写本地路径 "src"）
              "href": "https://取图的那个页面",              // 必填：这张图是从哪个页面拿的，「来源」按钮打开它
              "caption": "Yipetor 内置滚球慢食狗碗 · TikTok Shop 商品页",
              "via": "商品主图",        // 怎么拿到的：商品主图 / 文章配图 / 官网图 / 页面截图 / 专利附图（仅 P 组找不到商品图时）
              "screenshot": false,     // 整页或区域截图得来的填 true，图注会加“页面截图”
              "inline": "data:image/jpeg;base64,…"   // 内嵌备份图（build_issue.py 自动生成）
            }
          ],
          "highlight": "和同类不一样在哪里（一句话）",
          "brand": {                   // 必填（用户 2026-12-08 要求）：顺道介绍品牌
            "name": "品牌名",
            "intro": "品牌简介：哪国、哪年创立、定位和风格、主要渠道（1–2 句，查品牌官网 About 页或可靠报道）",
            "lines": "品牌主要在卖的产品线或代表产品，用顿号隔开",
            "url": "https://品牌官网（可选）"
          },
          "heat": {"type": "销量", "text": "FastMoss 统计 TikTok Shop 美国近 7 天售 9.6K 件……"},
          "why": "为什么在火",
          "judgement": "选品判断：供应链难度、差异化空间",
          "risk": "可选：专利、CPC/CE/FCC 等风险",
          "note": "可选：其他说明",
          "sources": [{"name": "FastMoss", "url": "https://..."}]
        }
      ]
    }
  ],
  "design_trends": [                   // 设计趋势，2–4 条，每条 1–2 张图
    {"title": "隐藏式磁吸结构", "text": "说明", "images": [ /* 同上图片对象 */ ]}
  ],
  "follow_up": [                       // 值得跟进，1–3 条
    {"label": "宠物益智慢食碗", "text": "为什么值得深挖"}
  ],
  "sources": {                         // 本期来源
    "distribution": [                  // 每类来源用了几条
      {"label": "A 电商热卖", "count": 2, "text": "FastMoss（TikTok Shop 美国 7 天榜）"}
      // 每行必须有 label 和整数 count。label 用 A 电商热卖 / B 买家购买与口碑 / C 众筹与新品首发 / D 设计媒体新品 / P 专利到期，参考未入选的写「参考，未入选」、count 0。条数不要写进 text，否则表格的类别和条数两列会空着，build_issue.py 会拦下。
    ],
    "unavailable": ["没能读到的来源及原因（可选）"],
    "notes": ["其他说明（可选）"]
  }
}
```

### 字段约定

- `heat.type` 用简短类型词：销量、排名、读者购买、社区口碑、众筹金额、媒体报道、设计奖 等；第三方数据在 `heat.text` 里写明是谁统计的（如“FastMoss 统计”“Similarweb 估算”）。
- 不允许 `"missing": true` 的图片对象：拿不到图就按取图流程换来源页面，实在拿不到就换产品。不要用无关图片或 AI 生成图。
- 取图用的页面和卡片来源不同时，把那个页面也加进这张卡的 `sources`。
- 同一张图用在产品卡和设计趋势里时，两处写同一个 `file` 即可。
- 链接只用来源页面本身的地址，不用图片文件地址、跳转链接或带追踪参数的地址。
- `classic: true` 的卡片会出现在「经典仍亮眼」筛选里；它的 `why` 那一栏在页面上显示为「为什么仍值得看」，请写明大约何时上市、为什么现在仍值得关注。
- `note` 显示为「补充」，`risk` 显示在浅红底的「风险」框里。
- `kit/sample-issue.json` 是 12-07 那期按这个格式写的完整示例（12-14 起补了一张 P 组示例卡，取自 12-14 那期）；已发布的 `issues/2026-12-07/data.json` 是同一期的最终文件（图片已是 `file`）。
- `price` 写价格区间或标价，超过 200 美元的产品本来就不该入选。

## 发布前自查

- `date` 是台北日期；`highlights` 正好 3 条，每条有 `label` 和 `text`。
- `groups` 正好 5 组，`key` 依次 A、B、C、D、P；没有产品的组写了 `none`。
- P 组每张卡有完整的 `patent`，到期日在窗口内，状态当天在 Google Patents 浏览器页面核对过；最多 5 张。
- 每张卡的 `type` 是固定品类表里的一个键；`classic` 只填 true 或 false（不写等于 false）。
- 每张卡都有 `name`、`type`、`category`、`price`、`highlight`、`heat.type`、`heat.text`、`why`、`judgement`、至少 1 个 `sources`；C 组每张卡有 `retail`。
- **查图闸门**（不过就不发布）：每张卡至少 1 张图，每张图都有 `file`（文件真的存在于 `issues/<日期>/img/`）、`inline` 备份图、`href`（取图的页面）和 `caption`；没有 `missing`；图长边 ≥400、短边 ≥200，不是纯色或过暗；逐张看过确认是这款产品。
- 每个 `href`、`url` 都是 https 来源页面地址。
- 文字里没有 HTML 标签；`data.json` 和 `issues.json` 都能被 `json.load` 读出来。

## 不要做的事

- 不要改 `index.html`，不要发布 `index.html` 或 `kit/` 下的文件。
- 不要为了排版把文字塞进 HTML；样式只由总页面决定。
- 不要删除或改写往期的 `issues/<日期>/` 文件（除非用户要求更正某一期）。
