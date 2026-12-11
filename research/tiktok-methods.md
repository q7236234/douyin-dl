# TikTok 解析方法（供「抖音无水印」v2.5，2026-12-11）

来源：GitHub `0xSPRK/ttdwn`（extract.py / resolve.py / http.py，全文读过）、
`yt-dlp/yt-dlp` 的 `tiktok.py`（关键片段）、`lrdcxdes/tikdl`（API 结构）。
本 VM 实测：公开视频 7106594312292453675（@tiktok 的 Minecraft 青蛙视频），
用本机 Python 直连（数据中心出口）逐条验证。

## 结论先行

- TikTok 和抖音同源：作品 ID 就是 aweme_id（19 位数字），`playAddr` 是无水印流，
  `downloadAddr` 是带水印的——和抖音一样只收 playAddr，downloadAddr 一律不碰。
- 三条门路都不要登录、不要签名：网页、移动 feed API、embed 播放器。
- CDN 链接是会话签名的：下载视频时必须带上请求页面时拿到的 Cookie，
  否则 Akamai 回 403。App 里解析和下载共用同一套 Cookie（`cookies` 表），
  正好满足这一点。

## 通道 1：网页（桌面 UA）——1080p 在这里

- URL：`https://www.tiktok.com/@{author}/video/{id}`（图文帖把 `video` 换成 `photo`）
  作者未知时 `https://www.tiktok.com/@x/video/{id}` 也能拿到同一条（本 VM 实测）。
- 头：桌面 Chrome UA + `Accept: text/html,...` + `Accept-Language: en-US,en;q=0.9`。
- 数据岛：`<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__">` 内 JSON →
  `__DEFAULT_SCOPE__` → `webapp.video-detail`（`statusCode` 须为 0）→
  `itemInfo.itemStruct`。找不到时按“有 id + video + author 的对象”递归找。
- 视频地址（按清晰度从高到低取）：
  `video.bitrateInfo[]` 每项的 `PlayAddr.UrlList[]`（带 `Height`/`Width`，
  本 VM 实测 6 档，首档 `adapt_lowest_1080_1`）、`video.playAddr`（字符串）、
  `video.PlayAddrStruct`（对象，`url_list`）。
- 其它字段：`desc`、`author.uniqueId` / `nickname`、`video.originCover` /
  `cover` / `dynamicCover`；图文帖：`imagePost.images[].imageURL.urlList[]`。
- **本 VM 实测：HTTP 200，412KB，数据岛在，`bitrateInfo` 6 档，首档 3 条 URL。**

## 通道 2：同一网页（移动 UA）

- 同上 URL，改用 iPhone Safari UA。页面结构相同，同一套解析。
- 作用：桌面 UA 被拦时换个身份再试一次。

## 通道 3：移动 feed API——最稳，不用作者

- URL：`https://{host}/aweme/v1/feed/?{query}`，host 按序试：
  `api-h2.tiktokv.com` → `api16-normal-c-alisg.tiktokv.com` →
  `api22-normal-c-alisg.tiktokv.com` → `api16-normal-useast5.us.tiktokv.com`。
- UA：`com.zhiliaoapp.musically/2021905030 (Linux; U; Android 13; en_US;
  Pixel 6a; Build/TQ3A.230805.001; Cronet/58.0.2991.0)`；
  头：`Accept: application/json`、`sdk-version: 2`、
  `x-tt-store-region: us`、`x-tt-store-region-src: did`。
- 参数（固定值 + 每次随机生成）：`version_code=190500`、`version_name=19.5.0`、
  `manifest_version_code=190500`、`update_version_code=190500`、
  `build_number=19.5.0`、`app_name=musically_go`、`aid=1340`、
  `channel=googleplay`、`device_platform=android`、`language=en`、`region=US`、
  `sys_region=US`、`carrier_region=US`、`timezone_name=America/New_York`、
  `timezone_offset=-14400`、`locale=en`、`ac=wifi`、`app_type=normal`、
  `op_region=US`、`pass-region=1`、`device_type=Pixel 6a`、`device_brand=google`、
  `device_model=Pixel 6a`、`os_version=13`、`os_api=33`、`resolution=1080*2400`、
  `dpi=420`、`aweme_id={id}`、`iid=7+18位随机数字`、`openudid/uuid=16位随机十六进制`、
  `device_id=19位随机数字`。**不需要 X-Argus / X-Gorgon 等签名**（那是
  `multi/aweme/detail` 接口要的，feed 接口不要）。
- 响应：`aweme_list[0]`（按 `aweme_id` 匹配）→
  `video.bit_rate[].play_addr.url_list`（无水印，一般到 720p）、
  `video.play_addr.url_list`、`video.play_addr_h264.url_list`；
  `video.download_addr` 带水印，永不取；图文帖：
  `image_post_info.images[].display_image.url_list`。
- **本 VM 实测：`api-h2.tiktokv.com` HTTP 200，`aweme_list` 9 条，
  首条 id 一致，`bit_rate` 4 档，首档 play_addr 有 1 条 URL
  （`v19e.tiktokcdn.com`）；`api16-normal-c-useast1a` 返回空体， host 列表里不放它。**

## 通道 4：embed 播放器——只用作者未知时

- URL：`https://www.tiktok.com/embed/v2/{id}`，桌面 UA。
- 数据岛：`<script id="__FRONTITY_CONNECT_STATE__">` → 递归找含 `itemInfos` 的对象 →
  `itemInfos.video.urls[]`（1 条流）、`authorInfos.uniqueId`、`itemInfos.text`、
  `itemInfos.covers[]`。
- 用途：短链解析后仍不知道作者时，先拿作者，再回通道 1 重试拿 1080p。
- **本 VM 实测：HTTP 200 但只有 8.5KB 外壳，没有数据岛——本 VM 上这条基本拿不到东西，
  只作兜底保留。**

## 通道 5：WebView 渲染——最后兜底

- 加载规范页（`https://www.tiktok.com/@{author}/video/{id}`），等渲染后取整页 HTML，
  重跑通道 1 的解析；再取 `video` 元素地址，只收 `tiktokcdn` 域名且不含
  `watermark` 的地址。

## 短链与链接形式

- 短链 `vt.tiktok.com / vm.tiktok.com / www.tiktok.com/t/` 跟随跳转（≤6 跳，
  桌面 UA）到规范页，再从路径里提 id 与作者。
- 接受：`tiktok.com`、`www/m.tiktok.com`、`vt/vm/v.tiktok.com`、
  `/@user/video/{id}`、`/photo/{id}`（图文）、`/embed/v2/{id}`、
  查询参数里的 `aweme_id/item_id/video_id`。
## v2.5 实现与验证（2026-12-11）

- 图标重画（Ty 说 v2.4 的丑，又补了一句“要像抖音，和苹果的样式差不多”）：
  黑底 + 白色音符 + 青/红错位影不变；底改成苹果式 squircle（超椭圆连续圆角，
  边平角顺）；音符重画成渐细弯旗（外缘张开、向下收成尖，不再是细尖钩或
  闭合圆弧），符头倾斜 -25°，整体放大居中，四周留白均匀；错位影只错约 2px。
  预览：`~/workspace/tools/douyin-apk/icon-preview-v2.5.png`（192px 大图 +
  圆形版 + 48px 原尺寸 + 48px 放大；自适应前景字形包围盒 115..302 / 90..333，
  落在 66dp 安全区 79..353 内）。
- App 内 5 条 TikTok 通道按序：规范页桌面 UA → 规范页移动 UA → feed API
  （4 个 host 轮询）→ embed（只拿作者，拿到就回通道 1 重试）→ WebView 渲染。
  短链先跟跳转；id 从链接直接提，作者/类型从链接提，短链解析后补。
  去重：`tiktok:<id>` 前缀，不和抖音撞；已下过 + 文件还在 → 批末汇总弹框
  「这条已经下过了」（不用了 / 再下一次），剪贴板自动路不弹框；文件删了重下。
  下载 Referer 按平台切（TikTok 用 `https://www.tiktok.com/`），Cookie 全程回带。
- **JVM 单元测试 `test/TkTest.java`（调 MainActivity 真正的 static 解析方法，
  喂本 VM 实测存下的真网页 411KB + 真 feed JSON 518KB）：27/27 通过**——
  网页解析出 18 条候选（首条 1080p 档 `v16-webapp-prime`），feed 解析出 15 条，
  全部不含 download/watermark；作者 `tiktok`、文案、封面都对；embed 合成岛
  解析出作者与流；URL 识别（规范/图文/embed/查询参数/短链无 id/抖音链接）
  全对。测试中发现的 2 个问题已修：`extractTikTokId` 加 host 校验（否则
  抖音 `/video/<id>` 也会误命中）；embed 测试数据里 authorInfos 应为
  itemInfos 的平级（按 ttdwn 的结构），不是嵌套。
- **本 VM 未验证的部分**：CDN 直链下载——带同会话 Cookie + Range 请求
  20 秒超时（不是 403，是慢/不通），所以“解析→下载”整条链没能在这台
  机房出口上跑通；WebView 渲染、弹框 UI、手机端 feed API 也只能 Ty 在手机上试。
- 构建：aapt2 → javac → d8 → zipalign → apksigner 全通过；APK 141,789 字节，
  md5 `c20e3a0cd1ba3b69adf389d7f4da68a9`，签名与 v2.2/v2.3/v2.4、IG、夸克
  同一调试密钥，可直接覆盖安装 v2.4。

## 无水印校验门（和抖音同一套）

- 只收 playAddr / bitrateInfo PlayAddr / bit_rate play_addr；
  含 `playwm` 的先替换再复检，替换后仍含 `playwm` 或含 `watermark` 一律拒绝；
  `downloadAddr` / `download_addr` 永远不进候选。
- 清晰度按 Height 从高到低排，取最高档的第一条 URL。
