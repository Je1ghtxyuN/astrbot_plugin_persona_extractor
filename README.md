# Persona Extractor

从群聊历史中自动提取用户对话特征，生成 AstrBot 可直接使用的人格配置。

## 功能

- 自动采集群聊消息（可关闭，兼容 self_learning）
- 提取对话对（@mention匹配）和独立消息
- 使用 LLM 分析说话风格
- 生成包含真实对话示例的人格配置
- 直接写入 AstrBot 人格数据库

## 命令

| 命令 | 权限 | 说明 |
|------|------|------|
| `/persona_gen run <QQ号> <名称> [别名]` | 管理员 | 从聊天记录生成人格 |
| `/persona_gen preview <QQ号>` | 管理员 | 预览提取结果 |
| `/persona_gen list` | 所有人 | 列出已有人格 |
| `/persona_gen update <名称>` | 管理员 | 更新已有人格 |
| `/persona_gen delete <名称>` | 管理员 | 删除人格 |
| `/persona_gen alias <名称> <别名>` | 管理员 | 设置别名 |

## 使用示例

```
/persona_gen preview 1666739971
/persona_gen run 1666739971 秋藤 也叫🦌🦌🦌
/persona_gen update 秋藤
/persona 秋藤
```

## 配置

在 AstrBot 管理面板中配置，或编辑 `data/config/astrbot_plugin_persona_extractor_config.json`。

主要配置项：
- `enable_collection` — 是否启用消息采集
- `read_self_learning_db` — 是否读取 self_learning 的数据
- `extraction_days` — 提取最近 N 天的消息
- `max_pairs` / `max_standalone` — 提取数量上限

## 数据来源

1. **插件自带采集**（默认开启）— 通过监听群聊消息自动采集
2. **self_learning 数据库**（可选）— 开启 `read_self_learning_db` 后合并读取

## 生成的人格格式

```
你是{name}（QQ：{id}）{aliases}。

【说话风格】
{LLM分析的风格描述}

【对话对】（展示回复模式）
{真实对话对}

【独立发言】（展示说话风格）
{真实独立消息}

注意事项：
- 保持以上对话中的说话风格和语气
- ...
```

## 依赖

- Python 标准库（无额外依赖）
- AstrBot >= 4.22.0
