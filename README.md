<div align="center">

# Persona Extractor 人格提取器

**AstrBot 插件** · 从群聊历史中自动提取用户对话特征，生成可直接使用的人格配置

[![License](https://img.shields.io/badge/license-AGPL--3.0-blue?style=flat-square)](LICENSE)
[![Version](https://img.shields.io/badge/version-v1.0.0-blue?style=flat-square)](https://github.com/Je1ghtxyuN/astrbot_plugin_persona_extractor/releases)
[![AstrBot](https://img.shields.io/badge/AstrBot-%3E%3D4.22.0-orange?style=flat-square)](https://github.com/Soulter/AstrBot)
[![Python](https://img.shields.io/badge/python-%3E%3D3.10-blue?style=flat-square)](https://www.python.org/)

</div>

---

## 功能特性

| 功能 | 说明 |
|------|------|
| 自动消息采集 | 监听群聊消息并存储到本地 SQLite 数据库，可关闭以兼容 self_learning |
| 对话对提取 | 通过 @mention 匹配提取用户间的对话对（主动回复 + 被动回复） |
| 独立消息提取 | 提取非 @mention 的日常发言，展示说话风格和用词习惯 |
| LLM 风格分析 | 调用 AstrBot 默认 LLM 分析说话风格、语气、口头禅、兴趣领域 |
| 人格配置生成 | 将原始对话 + 风格分析合并为 AstrBot 可直接使用的人格 system prompt |
| 多数据源支持 | 可同时读取插件自带采集数据和 self_learning 的 messages.db |
| 完整命令组 | 预览、生成、更新、删除、别名设置，一条命令搞定 |

## 工作原理

```
群聊消息 ──→ collector.py ──→ raw_messages 表（SQLite）
                                      │
                                extractor.py
                           （@mention 对话对匹配 + 独立消息过滤）
                                      │
                                analyzer.py
                           （LLM 分析说话风格，输出 JSON）
                                      │
                                generator.py
                     （组装 system prompt：风格 + 对话对 + 独立发言）
                                      │
                            AstrBot personas 表
                         （通过 persona_manager API 写入）
```

> [!NOTE]
> **核心理念：真实对话 > 人格总结**
>
> 生成的人格配置以用户的**真实对话记录**为主体（对话对展示回复模式，独立发言展示说话风格），LLM 风格分析作为补充而非替代。这比让 LLM 对一个人进行总结的效果更好。

## 安装

### 方式一：通过 AstrBot WebUI 安装（推荐）

1. 打开 AstrBot WebUI → 插件管理
2. 搜索 `astrbot_plugin_persona_extractor`
3. 点击安装

### 方式二：手动安装

```bash
# 进入 AstrBot 插件目录
cd /AstrBot/data/plugins

# 克隆仓库
git clone https://github.com/Je1ghtxyuN/astrbot_plugin_persona_extractor.git

# 重启 AstrBot
docker restart astrbot
```

## 使用

### 命令一览

| 命令 | 权限 | 说明 |
|------|------|------|
| `/persona_gen preview <QQ号>` | 管理员 | 预览提取结果（不生成人格） |
| `/persona_gen run <QQ号> <名称> [别名]` | 管理员 | 从聊天记录生成人格 |
| `/persona_gen update <名称>` | 管理员 | 用最新数据重新生成人格 |
| `/persona_gen list` | 所有人 | 列出所有已提取的人格 |
| `/persona_gen delete <名称>` | 管理员 | 删除人格 |
| `/persona_gen alias <名称> <别名>` | 管理员 | 设置别名描述 |

### 快速上手

```bash
# 1. 预览某个用户的提取结果
/persona_gen preview 1666739971

# 2. 生成人格（含别名）
/persona_gen run 1666739971 秋藤 也叫🦌🦌🦌

# 3. 切换到新人格
/persona 秋藤

# 4. 用最新消息更新人格
/persona_gen update 秋藤
```

### 生成的人格示例

```
你是秋藤（QQ：1666739971） 也叫🦌🦌🦌。

【说话风格】
语气：直接、幽默，偶尔带点暴躁
常用表达：妈的、绷不住、那没办法了、那去玩啊
互动模式：喜欢接话茬和吐槽，经常@别人互动
兴趣领域：游戏（CS2、战神）、校园生活

【对话对】（展示回复模式）
别人: 我感觉伤口好疼啊
秋藤: 可以

别人: 不懂啥时候出战神6
秋藤: 你没玩完啊

【独立发言】（展示说话风格）
秋藤: 插上把你主机炸了
秋藤: 绷不住
秋藤: 去撸一发

注意事项：
- 保持以上对话中的说话风格和语气
- 使用类似的词汇和表达方式
- 不要翻译用户名
- 不要使用过于正式的语言
```

## 配置

所有参数均可通过 AstrBot WebUI 的插件配置页面调整，也可直接编辑 `data/config/astrbot_plugin_persona_extractor_config.json`。

### 核心配置

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `enable_collection` | bool | `true` | 是否启用消息采集（如已安装 self_learning 可关闭） |
| `read_self_learning_db` | bool | `false` | 是否同时读取 self_learning 的消息数据 |
| `extraction_days` | int | `30` | 提取最近 N 天的消息 |
| `max_pairs` | int | `60` | 最大对话对数量 |
| `max_standalone` | int | `40` | 最大独立消息数量 |
| `extra_instructions` | text | `""` | 追加到人格提示词末尾的额外指令 |

### 高级配置

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `pair_time_window` | int | `120` | 对话对匹配时间窗口（秒） |
| `min_msg_length` | int | `3` | 消息最小长度 |
| `max_msg_length` | int | `100` | 消息最大长度 |
| `max_messages_per_user` | int | `5000` | 每用户最大消息存储量 |

### 配置示例

**自用模式**（已有 self_learning 采集数据）：
```json
{
  "enable_collection": false,
  "read_self_learning_db": true,
  "extraction_days": 60,
  "max_pairs": 100
}
```

**独立模式**（无 self_learning，自带采集）：
```json
{
  "enable_collection": true,
  "read_self_learning_db": false,
  "extraction_days": 30,
  "max_pairs": 60,
  "max_standalone": 40
}
```

## 数据来源

| 来源 | 说明 | 配置 |
|------|------|------|
| 插件自带采集 | 监听群聊消息自动存储 | `enable_collection: true` |
| self_learning 数据库 | 复用已有的消息采集数据 | `read_self_learning_db: true` |

两个数据源可以同时启用，提取时会自动合并去重。

## 支持平台

| 平台 | 支持 |
|------|------|
| QQ (aiocqhttp) | Yes |
| 其他平台 | 理论支持（消息采集依赖平台适配器） |

## FAQ

<details>
<summary>Q: 需要采集多久的消息才能生成人格？</summary>

建议至少 2 周的消息数据。消息越多，提取的对话对和独立发言越丰富，生成的人格越准确。可通过 `/persona_gen preview` 预览当前数据量。
</details>

<details>
<summary>Q: 生成的人格和 self_learning 有什么区别？</summary>

self_learning 是实时学习 bot 自身的对话风格演化；本插件是**从群成员的聊天记录中提取人格**，生成的 persona 可以让 bot 扮演该用户。两者互补，不冲突。
</details>

<details>
<summary>Q: LLM 分析失败了怎么办？</summary>

如果 LLM 调用失败（provider 不可用、超时等），插件会跳过风格分析，仅使用原始对话数据生成人格。功能不受影响，只是没有风格总结部分。
</details>

<details>
<summary>Q: 关闭采集后已有的消息会丢失吗？</summary>

不会。关闭 `enable_collection` 只是停止新消息的采集，已存储的消息仍在 SQLite 数据库中，可以继续用于人格生成。
</details>

<details>
<summary>Q: 可以同时使用 self_learning 和本插件的采集吗？</summary>

可以。同时开启 `enable_collection` 和 `read_self_learning_db`，提取时会合并两个数据源的数据。不会产生冲突。
</details>

## 开发

```bash
# 克隆仓库
git clone https://github.com/Je1ghtxyuN/astrbot_plugin_persona_extractor.git
cd astrbot_plugin_persona_extractor

# 项目结构
.
├── main.py              # 插件主逻辑：命令组 + 消息采集 hook
├── storage.py           # SQLite 消息存储层
├── extractor.py         # 对话对 + 独立消息提取
├── analyzer.py          # LLM 风格分析
├── generator.py         # 人格 system prompt 构建
├── metadata.yaml        # 插件元数据
├── _conf_schema.json    # 配置 Schema（WebUI 生成配置表单）
├── __init__.py          # Python 包标识
├── requirements.txt     # 依赖声明（无外部依赖）
└── README.md
```

## 许可证

[AGPL-3.0 License](LICENSE)
