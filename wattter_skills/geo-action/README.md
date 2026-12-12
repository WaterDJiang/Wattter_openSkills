# 用 GEO Action 把 Markdown 送到多个草稿箱

同一篇 Markdown 可以交给 GEO Action 分别适配微信公众号、知乎等平台。先看标题、配图和各平台的检查结果，确认后才创建可编辑草稿。**最后由你在平台编辑器里审核并公开发布。**

| 你想怎么用 | 需要安装什么 |
| --- | --- |
| 自己在 Chrome 侧栏导入文章 | 只装 [GEO Action 扩展](https://chromewebstore.google.com/detail/geo-action/jhghnpcgmihacibcaablneacmbjahdlp)，在 Chrome 登录目标平台 |
| 让本机 AI 按这份指南操作 | 装本目录的 `geo-action`、同一台电脑上的 Chrome 扩展、Node.js 18+ 和 `geo-action` CLI |
| 已经装过 CLI | 保留原来的调用名，直接做第 4 步的连接检查。已连通就不用重装 |

Skill 告诉 AI 如何操作。CLI 是本机命令行工具，安装时会一起注册 Chrome 的本机通信程序（Native Host），由 Chrome 按需启动。浏览器扩展负责使用你已登录的平台账号创建草稿。**只复制 Skill 目录不会安装 CLI 或浏览器扩展。**

## 1. 让 AI 找到这个 Skill

**已有用户**可以继续用 `$geo-action` 或 `/geo-action`。如果已有 CLI 随附的 Skill，先检查连接，无需另装第二份。旧版没有安装助手也能检查连接。先按第 4 步核对，只有缺少本机组件或明确要换绑时才回到第 2、3 步，使用下载目录中的助手。

**首次安装**可通过仓库首页的插件市场入口安装，或下载仓库后手动复制。手动安装时，把 **整个 `geo-action` 文件夹** 放到所用工具的技能目录，保留 [SKILL.md](SKILL.md)、[安装助手](scripts/install-bridge.mjs)、`agents/`、`README.md` 和 `requirements.txt`。无需安装 Python 依赖。同一工具选一种方式即可。已有同名目录时先核对，避免覆盖自定义文件。

| 工具 | 手动安装后的入口文件 | 如何调用 |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `~/.codex/skills/geo-action/SKILL.md` | `$geo-action 检查连接` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/geo-action/SKILL.md` | `/geo-action 检查连接` |
| 其他本机 AI | 通过工具的导入功能选择整个技能目录 | 确认它能识别 Skill、读本地文件并运行本机命令 |

`~` 表示用户主目录，Windows 对应 `%USERPROFILE%`。Codex 默认沿用 CLI 安装器放置的目录。如果你的版本只扫描 `~/.agents/skills/`，且完成第 3 步后仍找不到此技能，再将 `~/.codex/skills/geo-action` 整个目录复制到 `~/.agents/skills/`。通过公开插件市场安装时，可从 Claude Code 的 `/` 菜单选择 `/geo-action:geo-action`。

新会话中先发这一句，暂时不需要提供文章。

> 请用 geo-action 检查 GEO Action 的连接。缺少组件时告诉我下一步，安装或重新配对前先问我。不要创建草稿。

## 2. 安装 Chrome 扩展，找到当前扩展 ID

- 打开 [Chrome 应用商店的 GEO Action](https://chromewebstore.google.com/detail/geo-action/jhghnpcgmihacibcaablneacmbjahdlp)，选择「添加至 Chrome」，安装后点击扩展图标。
- 在侧栏进入 **设置 → CLI 与本地 AI**。如有「复制配置请求」，将请求贴到上面的 AI 会话。如果没有，复制页面所示的当前扩展 ID 即可。已装扩展、还没安装 CLI 的用户从这里开始。
- 同一台电脑可能有不同 Chrome 配置或扩展实例。只使用你要连接的那一个 ID，长度为 32 位，由小写 a 到 p 组成。不要拿下载页版本号或网址里的字符串代替。

**不需要填写 API Key。** 扩展 ID 用来指定连接对象，可以交给本机助手。安装器在本机生成连接凭据。不要把桥接令牌、Cookie、密码、API Key 或配置文件发给 AI、贴进工单或放进仓库。可选的插件内 AI 优化有独立配置，基础草稿流程无需配置它。

## 3. 安装 CLI 并配对一次

在终端或 Windows PowerShell 运行 `node --version`。需要 18 或更高版本，缺少时先从 [Node.js 官网](https://nodejs.org/zh-cn/download) 安装，再打开新终端。

**用 Skill 协助安装。** 如果已连接，AI 会跳过安装。缺少本机组件时，AI 会说明改动。核对扩展 ID 后再同意安装。助手校验 [官方 CLI 0.3.3 安装包](https://waterdjiang.github.io/geo-action-privacy/downloads/v0.3.3/) 的 SHA-256，安装 CLI、注册 Native Host 并绑定一个扩展 ID。换绑会替换原绑定。Windows 还会更新当前用户 PATH。

**自己运行助手。** 也可以在包含 `geo-action` 文件夹的上一级目录打开终端，确认接受上述改动，把下方中文替换为自己的 ID，再执行这一条命令。macOS、Linux 和 Windows PowerShell 通用。

```sh
node ./geo-action/scripts/install-bridge.mjs --extension-id "替换为当前扩展ID" --confirm
```

助手会把本版 `geo-action` 同步到 Codex 和 Claude Code，保留原调用名。它能识别 CLI 0.3.3 随附的旧版和与本版完全相同的目录。遇到其他版本、自定义文件或软链接时会停止。先核对并备份，勿直接删除原目录或改用强制覆盖。

<details>
<summary>只有 Chrome 插件，没有本目录，如何手动安装 CLI？</summary>

进入「设置 → CLI 与本地 AI」，展开手动安装，选择自己的系统。macOS/Linux 把插件给出的完整命令粘贴到终端，Windows 粘贴到 PowerShell。核对命令中的扩展 ID 后执行。也可从[公开下载页](https://waterdjiang.github.io/geo-action-privacy/downloads/v0.3.3/)下载对应安装包，按页面说明核对校验值。

公开版手动安装器会替换 Codex 和 Claude Code 的同名 `geo-action` 目录并更新配对。已有自定义目录时先停下核对。它附带的同名基础版可直接用来准备草稿，但不含本仓库的安装助手。

</details>

## 4. 在 Chrome 授权，在终端验收

保持 Chrome 和插件运行。回到「设置 → CLI 与本地 AI」，点击「启用 CLI 连接」，允许 Chrome 与本机应用通信。已经启用过就点「重新连接 CLI」。回到 AI 说「继续检查连接」，也可以在新终端执行以下命令。

```sh
geo-action --version
geo-action doctor --json
```

版本号能显示，说明终端能找到 CLI。`ok: true`、`data.extensionId` 与当前扩展一致、`data.compatibility` 为 `full`，说明已连通并完整兼容。扩展和 CLI 的版本号可以不同。`compatible_limited` 可继续明确指定平台的基础流程，其他能力以 `data.capabilities` 为准。

检查连接无需重装或换绑。明确指定平台时，无需修改已保存的发布清单。

连接检查不验证平台账号。请在同一 Chrome 配置中登录准备使用的平台。也可以先请 AI「只检查微信公众号和知乎是否已登录，先不要读取文章」。

## 5. 从一篇文章开始

把文章和图片放在同一项目中。比如 `article.md` 的正文用 `![示意图](./images/body.png)` 引用图片，封面另放在 `images/cover.png`。把下面的文件名换成实际可访问的路径。

**先准备。** 发给 AI 的第一条请求可以直接用这一句。

> 用 geo-action 把 ./article.md 准备为微信公众号和知乎草稿，封面用 ./images/cover.png。先列出标题、平台、正文图片、封面、缺图和提醒，停在准备结果。

**再确认。** 核对本次准备编号、平台、正文图片数量、封面、提醒及过期时间。缺图或有阻断项时先解决，改稿、改图、换平台或过期后重新准备。只做检查可以到此结束。确认无误再回复「确认按刚才这份准备结果创建两个平台的草稿」。

**看结果。** AI 会按任务编号跟踪每个平台。处理中只查原任务，避免重复创建。看到「草稿待确认」时，按提示到平台核验。看到「重复」时先检查已有草稿。展示结果后若要查看，另行回复「打开这次任务返回的所有可用草稿」。在各平台检查正文、图片和排版后，自行决定是否公开发布。

### 已熟悉 CLI 时

在文章目录执行。下面以 `platforms list` 返回 `wechat` 和 `zhihu` 为例。最后一条只准备，未创建平台草稿。

```sh
geo-action platforms list --json
geo-action auth check --platform wechat --json
geo-action auth check --platform zhihu --json
geo-action draft prepare "./article.md" --platform wechat,zhihu --cover "./images/cover.png" --json
```

没有封面时去掉 `--cover`。当 CLI ≥ 0.3.1 且 `data.capabilities.savedPreferences` 为 true 时可以使用已保存清单和标签。先运行 `geo-action publish-lists list --json`，再用 `--publish-list current` 替换 `--platform wechat,zhihu`。两者只能选一个。不要同时省略两者，否则 CLI 会默认选择全部平台。额外正文图片用 `--asset`，保存的标签只在主动选择 `--use-saved-tags` 时使用。

创建前运行 `node -p "require('node:crypto').randomUUID()"` 生成本次请求编号，连同准备编号一起留存。如果创建响应中断，已有任务编号就先查原任务，不要重新准备或重复创建。确认需要重试同一次请求时沿用原准备编号和请求编号。

| 准备结果已核对后，按需逐条执行 | 命令，替换引号内的占位文字 |
| --- | --- |
| 本人已确认创建，用准备返回的 `data.preparedId` | `geo-action draft create "准备编号" --confirm --request-id "本次请求编号" --json` |
| 看当前进度，用创建返回的 `data.id` | `geo-action task get "任务编号" --json` |
| 等待全部平台完成 | `geo-action task watch "任务编号" --json` |
| 只停止未开始的项目，保留已有草稿 | `geo-action task cancel "任务编号" --json` |
| 看完结果后，确认要打开本任务的可用链接 | `geo-action task open "任务编号" --confirm --json` |

### 遇到问题

| 看到的情况 | 下一步 |
| --- | --- |
| AI 找不到技能 | 检查第 1 步的目录层级，确认能看到 `SKILL.md`，再开新会话。能运行 CLI 不代表 AI 已识别 Skill |
| 找不到命令 | 重开终端。macOS/Linux 试 `~/.local/bin/geo-action --version`，PowerShell 试 `& "$env:LOCALAPPDATA\GeoAction\bin\geo-action.cmd" --version` |
| `HOST_NOT_INSTALLED` | 核对当前扩展 ID 和安装位置，按第 3 步补装本机组件 |
| `BRIDGE_UNAVAILABLE`、超时或 `AUTH_FAILED` | 先在同机终端复查，再按第 4 步授权或重连。终端能用而 AI 不能用时，检查 AI 的本机命令权限 |
| 校验失败、目录冲突、ID 不符或版本不兼容 | 停止安装或写入，核对下载来源、原目录和目标实例。不要绕过校验、删除令牌或自动重装 |
| 平台未登录、验证码或风控 | 在 Chrome 中自行处理，再检查对应平台登录状态 |
| `CONTENT_BLOCKED` 或缺图 | 按准备结果修正文稿和图片路径，再次准备并确认 |
