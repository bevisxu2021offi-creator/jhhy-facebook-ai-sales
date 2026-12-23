# 官网知识审核

本次按知识库章节指定的 [JHHY HOUSE](https://jhhycontainerhouse.com/) 抓取，使用 robots.txt 和固定公开 URL，间隔至少 1.5 秒。不跟随任意外站、不访问后台或表单。共保存 18 份条目，含一份站点地图索引。背景中另列 mzecohouse.com 和 Hebei Modular Green Building Technology Co., Ltd.，本次没有确认两个域名及法人归属，不能混用品牌、认证和客户案例。

- [About Us](https://jhhycontainerhouse.com/about-us) 自述从事模块化建筑、集装箱房生产出口与国际营地项目，涉及夹芯板生产及焊接、切割、涂装。出口经验属于企业自述，不推导国别业绩或信用。
- [Contact Us](https://jhhycontainerhouse.com/contact-us) 列示 info@jhhycontainerhouse.com、+86 18630605462 和河北廊坊燕郊地址。联系信息使用前须复核。
- 分类页核实 Z-Type Folding Container House、Flat Pack Container House、Detachable Container House、Expandable Container House。主页另列 Mobile Home、Apple Cabin、Portable Toilet、Space Capsule House，未完成这些系列详情审核。通用 Folding Container House、Prefabricated House、Modular Building 和营地、宿舍、办公室不能仅凭关键词当成独立在售型号。
- 详情标题出现 20ft Z-Type Folding、20ft 与 40ft Expandable，以及工地办公室用 Detachable。可归纳便于运输、安装及布局可定制等方向。标题并非精确尺寸表。墙板厚度、钢材、门窗、保温、装载量、工期、运费及具体配置需项目资料确认。
- [胜利油田模块化生活营地](https://jhhycontainerhouse.com/jhhy-container-camp/shandong-shengli-oilfield-modular-living-camp-project352-units) 页面标题标注 352 units，未经独立核实。[证书页面](https://jhhycontainerhouse.com/honor) 文本不足以确认认证名称、有效期和适用产品。不得据此承诺。

所有网页默认待审核、不可对外。点“刷新官网”或运行 ./scripts/update-knowledge.sh。公开页面按固定列表重读，内容 hash 未变化时跳过入库。新版本须重新审核。数据库保留历史，界面展示文本差异前 3000 字符。页面抓取时间不同于原文发布日期。站点地图仅收录索引，不递归抓取；新增路径需加入 scripts/crawl.py。管理员导入的文件进入本地库，知识目录仅用于公开种子。内部条目在员工响应和检索中排除，无法自动辨识全部商业机密，敏感文件只能选内部。

检索使用关键词交集与 512 维字符片段哈希向量余弦相似度，取最多三条最新有效、已审核且公开的资料。SQLite 本地计算，PostgreSQL 分支调用 pgvector，未建立语义向量索引。可在添加话术时把产品名改成 Expandable，录入精简的英文介绍并审核公开。只有短英文销售话术可拼接进人工审核草稿，原始网页、上传文件和外部报告不直接写入客户回复。

## 抓取清单

- [Container House Manufacturer for Modular Buildings | JHHY](https://jhhycontainerhouse.com/) · [本地条目](../knowledge/company/0.json) · 6840 字符
- [sitemap_index.xml](https://jhhycontainerhouse.com/sitemap_index.xml) · [本地条目](../knowledge/company/1.json) · 441 字符
- [About Us | JHHY HOUSE](https://jhhycontainerhouse.com/about-us) · [本地条目](../knowledge/company/2.json) · 2383 字符
- [Contact Us | JHHY HOUSE](https://jhhycontainerhouse.com/contact-us) · [本地条目](../knowledge/company/3.json) · 833 字符
- [Certificates | JHHY HOUSE](https://jhhycontainerhouse.com/honor) · [本地条目](../knowledge/company/4.json) · 444 字符
- [Quality & Service | JHHY HOUSE](https://jhhycontainerhouse.com/custom-service) · [本地条目](../knowledge/company/5.json) · 5517 字符
- [After-Sales Service | JHHY HOUSE](https://jhhycontainerhouse.com/after-sales-service) · [本地条目](../knowledge/company/6.json) · 1533 字符
- [Projects | JHHY HOUSE](https://jhhycontainerhouse.com/articlecategory/projects) · [本地条目](../knowledge/company/7.json) · 3641 字符
- [News | JHHY HOUSE](https://jhhycontainerhouse.com/articlecategory/news) · [本地条目](../knowledge/company/8.json) · 2373 字符
- [FAQ | JHHY HOUSE](https://jhhycontainerhouse.com/articlecategory/faq) · [本地条目](../knowledge/company/9.json) · 3093 字符
- [Shengli Oilfield Modular Living Camp Project (352 units) | JHHY HOUSE](https://jhhycontainerhouse.com/jhhy-container-camp/shandong-shengli-oilfield-modular-living-camp-project352-units) · [本地条目](../knowledge/company/10.json) · 3562 字符
- [Z-Type Folding Container House - JHHY Container House](https://jhhycontainerhouse.com/category/z-type-folding-container-house) · [本地条目](../knowledge/products/11.json) · 1418 字符
- [Flat Pack Container House - JHHY Container House](https://jhhycontainerhouse.com/category/flat-pack-container-house) · [本地条目](../knowledge/products/12.json) · 1692 字符
- [Detachable Container House - JHHY Container House](https://jhhycontainerhouse.com/category/detachable-container-house) · [本地条目](../knowledge/products/13.json) · 1590 字符
- [Expandable Container House - JHHY Container House](https://jhhycontainerhouse.com/category/expandable-container-house) · [本地条目](../knowledge/products/14.json) · 1755 字符
- [20ft Z-Type Folding Container Home | JHHY HOUSE](https://jhhycontainerhouse.com/product/20ft-z-type-folding-container-home-for-portable-project-housing/) · [本地条目](../knowledge/products/15.json) · 2624 字符
- [Detachable Container House for Site Offices | JHHY HOUSE](https://jhhycontainerhouse.com/product/detachable-prefabricated-container-house-for-site-offices/) · [本地条目](../knowledge/products/16.json) · 2620 字符
- [20ft & 40ft Expandable Container Homes | JHHY HOUSE](https://jhhycontainerhouse.com/product/20ft-40ft-expandable-modular-home-for-multi-room-accommodation/) · [本地条目](../knowledge/products/17.json) · 2798 字符

## V2 核查

2026-12-23 再读 robots.txt 和固定列表。两轮请求分别有一个页面连接失败，互补覆盖 18 个条目。三款产品详情补充官网 og:image 来源链接，原有标题不等于已批准参数。V2 用户刷新写入各自数据目录，公开与内部知识包分开导出。公开导出只使用最新有效且审核通过的公开版本，导入后重新审核。不得将员工的价格资料、客户消息、导出包复制进源码。
