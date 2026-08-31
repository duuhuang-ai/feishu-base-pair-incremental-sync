# 飞书多维表格增量同步

`feishu-base-pair-incremental-sync` 用于把一组或多组飞书多维表格按“原数据表 → 新数据表”做增量追加。每组任务使用用户指定的日期/时间核对字段计算断点，只追加新记录，不删除、不覆盖、不修改字段结构。

## 安全原则

- 所有飞书操作优先使用已认证的 `lark-cli`。
- 第一次只能 dry-run；必须先汇报每张表预计追加条数。
- 用户明确回复“执行”“继续同步”等确认后，才能使用 `--execute` 写入。
- 字段缺失、语义错位、选项不兼容时停止对应任务，不硬写脏数据。
- 不删除旧记录、不清空目标表、不新增字段/选项、不创建新表。

## 需要提供的任务格式

```text
1. 数据名称：事业单位汇总
   原数据：https://xxx.feishu.cn/base/...?table=xxx&view=xxx
   新数据：https://xxx.feishu.cn/base/...?table=xxx&view=xxx
   核对字段：更新时间
```

每组必须包含数据名称、原数据链接、新数据链接和核对字段。核对字段应是“更新时间”“发布时间”“录入时间”等能判断增量断点的日期/时间字段。

## 安装

```bash
git clone https://github.com/duuhuang-ai/feishu-base-pair-incremental-sync.git
mkdir -p ~/.codex/skills
cp -R feishu-base-pair-incremental-sync ~/.codex/skills/feishu-base-pair-incremental-sync
```

目录结构：

```text
feishu-base-pair-incremental-sync/
├── SKILL.md
├── agents/openai.yaml
├── scripts/pair_incremental_sync.py
└── tests/test_pair_incremental_sync.py
```

## 依赖

- Python 3.10 或更高版本。
- 已安装并完成认证的 `lark-cli`。
- 当前身份对原表有读取权限、对新表有编辑权限。
- 不需要在对话或配置中粘贴飞书密钥、Token 或密码。

## 调用示例

```text
使用 $feishu-base-pair-incremental-sync 处理下面 3 组飞书多维表格。先 dry-run，汇总每组待追加数量，等我确认后再写入。

{{按规定格式粘贴任务}}
```

## 脚本用法

Agent 会把结构化任务写入临时 JSON，而不是让脚本直接解析自然语言。

预演：

```bash
python3 scripts/pair_incremental_sync.py \
  --config /tmp/feishu-sync-tasks.json \
  --dry-run
```

用户确认后执行：

```bash
python3 scripts/pair_incremental_sync.py \
  --config /tmp/feishu-sync-tasks.json \
  --execute \
  --output-json /tmp/feishu-sync-result.json
```

常用参数包括 `--today YYYY-MM-DD`、`--batch-size 50`、`--no-sort`、`--output-json` 和 `--verbose`。

## 增量与去重规则

增量范围：

```text
原表记录日期 > 新表最新日期
原表记录日期 <= 今天
```

目标表为空时，同步原表中不晚于今天的全部可解析记录。日期支持 `YYYY-MM-DD`、斜杠、点号、中文年月日和省略年份的月日格式。

追加前会同时与目标表已有记录和本批待写记录去重。优先使用公告链接、原文链接、投递链接、URL 等字段；没有链接时使用单位/公司/标题/岗位与核对日期组合键。

## 字段处理

- 默认只写原表和目标表共有字段。
- 文本、URL、电话和邮箱会转成文本。
- 数字字段仅在可安全转换时写入。
- 单选/多选只使用目标表已有选项。
- 人员、附件、公式和查找引用字段默认跳过。
- 核对字段任一侧缺失时，该组任务失败且不写入。

## 执行后验证

脚本会重新读取日期字段，确认新表是否追到原表在“今天”范围内的最新日期。默认尝试把目标视图按核对字段倒序；排序失败不会回滚已成功写入的数据，而会在结果中单独标记。

## 本地测试

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

测试不应连接真实飞书或写入生产表。

## 常见问题

**只给了两个表链接可以执行吗？** 不可以。必须补充核对字段，Skill 不会猜断点。

**dry-run 显示 0 条？** 核对目标表最新日期、原表日期格式、视图范围和去重字段。

**某个单选值没写入？** 目标表没有对应选项时会跳过，Skill 不会自动新增选项。

## 许可证

本仓库的自有 Skill 文本和脚本采用 [MIT License](LICENSE)。飞书平台、`lark-cli`、用户表格数据和第三方链接内容受各自条款与权限控制，不自动纳入 MIT。

