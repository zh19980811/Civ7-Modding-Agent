# Steam Workshop · 双语发布工作流

## 简体中文

适用于 Windows 64 位 Python、已登录的 Steam 和已安装的《文明 VII》开发工具。仅支持当前账号拥有、通过文明 VII 开发工具创建的现有普通模组条目。此流程只更新标题和简介。封面、文件、标签和可见性由原有发布流程维护。只更新文件时，请勿重复提交标题或简介。

1. 更新本仓库并重启 MCP 服务。调用 `civ7_status` 检查 `workshop_sdk`。服务会检查 Steam 注册表和库目录。如果找不到，请给 MCP 服务设置 `CIV7_UPLOADER_DIR`，指向可信官方安装中的 `SteamWorkshopUploader/Win64` 绝对路径。服务会从该目录加载 DLL。
2. 调用 `workshop_locales_preview`，只传数字 `item_id` 可读取两个语言版本。Steam 可能将缺失的翻译回退到英文。
3. 按下方格式同时提供两份文案重新预览。检查 `before`、`target`、`changed`。没有差异就停止。标题最多 128 字节，简介最多 7999 字节，按 UTF-8 计算。工具会简单检查文字语言，请人工确认译文。
4. 如需发布，在 MCP 客户端的服务器配置中将环境变量 `CIV7_ENABLE_WORKSHOP_WRITE` 设为 `1` 并重启。与实机测试开关独立。请保留客户端对写入工具的逐次确认。
5. Agent 应展示条目 ID 和两份文案，获得作者明确同意后，使用相同输入调用 `workshop_locales_update`，另传 `confirm_item_id`（同一数字）及预览返回的 `preview_sha256`。确认码用于检查内容是否变化，无法代替作者授权。
6. 检查 `verified` 和 `after`。两个语言分别提交，可能部分成功。遇到超时或回读不符时先重新预览，确认剩余差异后再操作。原文保存在下方本地目录，恢复时把备份中的 `before` 填回预览参数。不要提交备份到 Git。

## Example · 示例

Replace the example ID and text before previewing. 请替换示例编号和文案。

```json
{
  "item_id": 1234567890,
  "schinese_title": "山谷奇观",
  "schinese_description": "为游戏添加一座山谷奇观。",
  "english_title": "Valley Wonder",
  "english_description": "Adds a wonder in a mountain valley."
}
```

Local backups · 本地备份

`%USERPROFILE%\AppData\Local\Civ7-Modding-Agent\locales-backups`

## English

Use 64-bit Python on Windows, sign in to Steam and install Civilization VII Development Tools. This workflow edits titles and descriptions on existing regular mod items created with those tools and owned by the signed-in account. Keep files, preview art, tags and visibility in your existing publishing process. Omit title and description setters when uploading files alone.

1. Update the server and restart your MCP client. Check `workshop_sdk` in `civ7_status`. Discovery uses Steam and its library folders. To override detection, set `CIV7_UPLOADER_DIR` to the absolute path of the trusted official `SteamWorkshopUploader/Win64` directory. The worker loads a DLL there.
2. Call `workshop_locales_preview` with a numeric `item_id` to read both languages. Steam may return English when a translation is missing.
3. Preview again with all five fields above. Compare `before`, `target` and `changed`. Stop if nothing changed. The UTF-8 limits are 128 bytes for titles and 7999 for descriptions. Review both translations manually after the basic language checks.
4. For publishing, add `CIV7_ENABLE_WORKSHOP_WRITE=1` to the MCP server environment and restart it. This setting is independent of live game tests. Keep per-call approval enabled in the client.
5. The agent should show the item ID and both drafts and obtain explicit author approval. Call `workshop_locales_update` with the same fields plus `confirm_item_id` set to the same number and the returned `preview_sha256`. The hash checks for changes. It cannot establish consent.
6. Check `verified` and `after`. Each language is submitted separately. If a request times out or verification fails, preview again before retrying any remaining changes. To restore an old version, preview the saved `before` values from the local backup directory above. Keep backups out of Git.
