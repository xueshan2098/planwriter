---
name: log-to-daily
description: Log activities and operations to an Obsidian daily note. Use when the user says "log this", "log to daily", "record what I did", "save to obsidian", "/log-to-daily", or wants to keep a running log of their work session in Obsidian. Also use proactively at the end of significant operations or when the user asks to track progress. Supports Chinese and English output.
user-invocable: true
allowed-tools:
  - Read
  - Write
  - Bash
  - Edit
  - Glob
---

# /log-to-daily — 将操作记录到 Obsidian 每日笔记

Logs the user's operations and activities during this Claude Code session to an Obsidian-compatible daily note (Markdown with YAML frontmatter). Supports both Chinese and English output — use the language the user is speaking.

## 配置 (Configuration)

配置存储在 `~/.claude/log-to-daily/config.json`。如果文件不存在，请引导用户设置。

```json
{
  "vaultPath": "C:/Users/Administrator/Documents/Obsidian Vault",
  "dailySubfolder": "Daily",
  "template": "YYYY-MM-DD",
  "timezone": "Asia/Shanghai",
  "language": "auto"
}
```

| 字段 | 说明 | 默认值 |
|------|------|--------|
| `vaultPath` | Obsidian 仓库的绝对路径（**必须设置**） | — |
| `dailySubfolder` | 每日笔记存放的子文件夹 | `Daily` |
| `template` | 文件名日期格式 | `YYYY-MM-DD` |
| `timezone` | IANA 时区（如 `Asia/Shanghai`） | 系统时区 |
| `language` | 输出语言：`auto`（跟随对话）、`zh`（中文）、`en`（英文） | `auto` |

### 首次设置

1. 用户说 `/log-to-daily` 但没有配置时，询问他们的 Obsidian 仓库路径
2. 创建 `~/.claude/log-to-daily/` 目录（如果不存在）
3. 写入 config.json
4. 确认设置成功，并告知用户可以用 `/log-to-daily` 开始记录

## 使用方式 (Usage)

### 1. `/log-to-daily config [vault-path]`
配置或查看 Obsidian 仓库路径。

- `vault-path` 可选：不传则显示当前配置，传入则更新配置为新路径
- 如果传入路径但目录不存在，询问用户是否要先创建

### 2. `/log-to-daily "活动描述"`
记录一条具体的活动到今日笔记。

示例：
- `/log-to-daily "修复了用户登录页面的 CSRF 漏洞"`
- `/log-to-daily "重构了数据库查询层，将查询时间从 2s 降到 200ms"`

### 3. `/log-to-daily` (无参数)
回顾最近的对话上下文（最近 ~20 次工具调用），自动：
- 总结完成了什么工作
- 记录关键决策、修复的 bug、新增的功能、修改的文件
- 将总结写入今日笔记

### 4. `/log-to-daily --status` 或 `/log-to-daily -s`
显示今日所有条目文件的摘要（每个文件的标题行），不修改内容。

### 5. `/log-to-daily --open`
用系统默认编辑器打开今日最新的条目文件。如需查看其他条目，可用 `--list` 获取文件列表。

### 6. `/log-to-daily --list [n]`
列出最近 n 条记录的文件名和标题（默认 10 条）。按从新到旧排序。

## 每日笔记格式 (Daily Note Format)

每条记录独立成文件，文件名带序号，方便同一天写多条日记。

文件路径：`<vaultPath>/<dailySubfolder>/<date>#<seq>.md`

例如：`Daily/2026-06-16#1.md`、`Daily/2026-06-16#2.md`

### 文件内容模板：

```markdown
---
tags: [daily]
created: 2026-06-15T09:00:00
modified: 2026-06-15T09:00:00
seq: 1
---

# 2026-06-15 星期一 #1

### 🕐 09:00 - 10:30 任务标题

修复了用户登录页面的 CSRF 漏洞。

**涉及文件：**
- `src/auth/login.tsx`
- `src/middleware/csrf.ts`

**备注：** 使用了 double-submit cookie 模式。
```

## 日志条目分类与 Emoji 前缀

每条记录前加上对应类别的 emoji，让日志一目了然：

| 类别 | Emoji | 适用场景 |
|------|-------|---------|
| 新功能 | ✨ | 新增功能、特性 |
| Bug 修复 | 🐛 | 修复 bug |
| 重构 | 🔨 | 代码重构、优化结构 |
| 性能 | ⚡ | 性能优化 |
| 文档 | 📚 | 写文档、注释 |
| 测试 | 🧪 | 写测试、测试修复 |
| 配置 | 🔧 | 修改配置、环境搭建 |
| 样式 | 🎨 | UI/UX 调整 |
| 安全 | 🔒 | 安全相关 |
| 部署 | 🚀 | 部署、发布 |
| 调研 | 🔍 | 调研、学习 |
| 杂项 | 📌 | 其他 |

## 执行步骤 (Execution Steps)

当用户调用 `/log-to-daily` 时，按以下步骤执行：

### Step 1: 加载配置

1. 检查 `~/.claude/log-to-daily/config.json` 是否存在
2. 如果不存在，询问用户 Obsidian 仓库路径，创建配置
3. 读取并解析配置
4. 验证 `vaultPath` 指向的目录是否存在

### Step 2: 确定要记录的内容

根据用户的参数确定内容：

- **有参数**（`"修复了 xxx"`）：直接用用户提供的内容
- **无参数**：回顾最近 ~20 次工具调用，分析对话上下文，提取：
  - 今天/本次会话完成了哪些工作
  - 修改了哪些文件
  - 做出了什么决策
  - 还有哪些待办事项
- **`--status`** 或 **`-s`**：跳过记录，直接显示今日笔记内容

### Step 3: 格式化日志条目

按以下格式构建条目（用 `scripts/log-to-daily.sh` 辅助生成时间戳等）：

```markdown
### 🕐 HH:mm - HH:mm <emoji> <标题>

<详细描述>

**涉及文件：**
- `<文件路径>`

**备注：** <任何补充说明>
```

- 时间使用配置的时区
- 标题简洁明了（10-20 字）
- 描述说明做了什么、为什么要做、结果如何
- 文件路径用反引号包裹

### Step 4: 写入文件

1. 用 `scripts/log-to-daily.sh next-seq <date> <vaultPath>/<dailySubfolder>` 获取当前日期的下一个序号
2. 构建文件路径：`<vaultPath>/<dailySubfolder>/<date>#<seq>.md`
3. 确保子文件夹存在
4. 用 `scripts/log-to-daily.sh create-entry <dir> <date> <seq> <weekday> <iso> <entry>` 创建新的条目文件
   - 脚本会自动生成 YAML frontmatter、标题和序号
5. 每个日志条目都作为一个独立的文件保存，不会修改已有文件

### Step 5: 确认

向用户显示已写入的内容摘要，格式如下：

```
✅ 已记录到 Obsidian 每日笔记

📋 2026-06-15 #1
└─ 🕐 09:00 ✨ 新增用户头像上传功能

📁 /path/to/vault/Daily/2026-06-15#1.md
```

## Helper Script

技能包含一个辅助脚本 `scripts/log-to-daily.sh`，负责处理以下确定性操作：

1. **日期格式化**：`scripts/log-to-daily.sh date [timezone]` — 输出 `2026-06-15` 格式的今天日期
2. **周几计算**：`scripts/log-to-daily.sh weekday [timezone]` — 输出中文的星期几
3. **时间戳**：`scripts/log-to-daily.sh timestamp [timezone]` — 输出 `HH:mm` 格式的当前时间
4. **ISO 时间**：`scripts/log-to-daily.sh iso [timezone]` — 输出 ISO 8601 时间戳
5. **文件存在检查**：`scripts/log-to-daily.sh exists <filepath>` — 检查文件是否存在
6. **获取下一个序号**：`scripts/log-to-daily.sh next-seq <date> <dir>` — 扫描 `<dir>/<date>#*.md` 文件，返回下一个可用序号（从 1 开始）
7. **创建条目文件**：`scripts/log-to-daily.sh create-entry <dir> <date> <seq> <weekday> <iso> <entry>` — 创建新的编号日记文件，包含 frontmatter、标题和条目内容
8. **列出条目**：`scripts/log-to-daily.sh list-entries <dir> <date>` — 按倒序列出某天的所有条目文件
9. **读取条目**：`scripts/log-to-daily.sh read-entry <dir> <date> <seq>` — 读取指定编号的条目文件
10. **计数**：`scripts/log-to-daily.sh count <dir> <date>` — 统计某天的条目文件数
11. **最近条目**：`scripts/log-to-daily.sh last-entries <dir> <date> [n]` — 列出最近的 n 个条目文件（默认 10）

遗留命令（仍可用但不再推荐使用）：
- `init`、`append`、`update-modified` — 用于旧版单文件每日笔记

始终使用这个脚本处理日期、时间、文件操作，而不是手动格式化。

## 注意事项

1. **不要重复记录**：如果同一内容已经记录到今日笔记，不要重复创建新的条目文件。使用 `list-entries` 检查当日已有哪些记录。每条记录独立一个文件，不会互相影响。
2. **保留已有内容**：每个条目文件只包含一条记录，不会修改已有文件。
3. **条目顺序**：序号从 1 开始递增，`create-entry` 会自动为最新文件，`list-entries` 输出时按序号倒序排列，方便快速查看最新活动。
4. **文件编码**：所有文件使用 UTF-8 编码。
5. **目录不存在**：如果 vault 路径不存在，提示用户并建议创建或重新配置。
6. **中文环境**：如果用户使用中文，日期格式中使用中文月份和星期几（如 "2026年6月15日 星期一"）。
7. **语言一致性**：`language` 配置为 `auto` 时，跟随用户对话语言输出；设置为 `zh` 或 `en` 时强制使用指定语言。
8. **# 符号说明**：文件名中的 `#` 是序号分隔符（如 `2026-06-16#1.md`），在 Obsidian 中文件链接使用 `[[文件名]]` 语法时 `#` 可能被识别为标题锚点。建议通过搜索或 Daily 插件浏览这些文件，而非直接使用 wiki 链接引用。

## 与 Obsidian 的集成

该技能生成标准的 Markdown 文件，直接放在 Obsidian vault 中，因此：

- Obsidian 会自动识别并索引这些文件
- 每条日志独立文件，便于单独查看和管理
- Daily Notes 插件（如果启用）会显示在日历视图中
- 可以使用 Obsidian 的搜索、标签、反向链接等功能
- 其他 Obsidian 插件（如 Dataview、Templater）可以进一步处理这些笔记
- 如需在同一天的所有条目间导航，可以在 Obsidian 中按文件名排序查看
