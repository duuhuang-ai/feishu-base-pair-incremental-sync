import datetime as dt
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "pair_incremental_sync.py"
spec = importlib.util.spec_from_file_location("pair_incremental_sync", SCRIPT)
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


class PairIncrementalSyncTests(unittest.TestCase):
    def test_parse_base_url_extracts_base_table_and_view(self):
        parsed = mod.parse_base_url(
            "https://example.feishu.cn/base/WWPmb3LPGaTErNsNawKcuFENnyd?table=tblCDuFNkTMGFIEh&view=vewzwWThHm"
        )
        self.assertEqual(parsed.base_token, "WWPmb3LPGaTErNsNawKcuFENnyd")
        self.assertEqual(parsed.table_id, "tblCDuFNkTMGFIEh")
        self.assertEqual(parsed.view_id, "vewzwWThHm")

    def test_load_config_requires_all_task_fields(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump({"tasks": [{"name": "事业单位汇总", "source_url": "x"}]}, fh, ensure_ascii=False)
            path = fh.name
        with self.assertRaisesRegex(ValueError, "target_url"):
            mod.load_config(path)

    def test_parse_date_supports_chinese_month_day_with_current_year(self):
        today = dt.date(2026, 6, 12)
        self.assertEqual(mod.parse_date("6月10日", today), dt.date(2026, 6, 10))
        self.assertEqual(mod.parse_date("2026年6月10日", today), dt.date(2026, 6, 10))

    def test_record_key_prefers_normalized_markdown_link(self):
        key = mod.record_key({"公告链接": "[查看](HTTPS://Example.com/a/)"}, "更新时间", dt.date(2026, 6, 12))
        self.assertEqual(key, "link:https://example.com/a")

    def test_build_plan_filters_after_target_latest_and_dedupes(self):
        task = mod.SyncTask(
            name="事业单位汇总",
            source=mod.BaseRef("src", "tbl1", "view1"),
            target=mod.BaseRef("dst", "tbl2", "view2"),
            checkpoint_field="更新时间",
        )
        source_fields = {"更新时间": {"name": "更新时间", "type": "datetime"}, "公告链接": {"name": "公告链接", "type": "text"}}
        target_fields = {"更新时间": {"name": "更新时间", "type": "datetime"}, "公告链接": {"name": "公告链接", "type": "text"}}
        source_records = [
            ("s1", {"更新时间": "2026-06-10", "公告链接": "https://old.example/a"}),
            ("s2", {"更新时间": "2026-06-11", "公告链接": "https://new.example/a"}),
            ("s3", {"更新时间": "2026-06-11", "公告链接": "https://new.example/a/"}),
            ("s4", {"更新时间": "2026-06-13", "公告链接": "https://future.example/a"}),
        ]
        target_records = [("t1", {"更新时间": "2026-06-10", "公告链接": "https://old.example/a/"})]
        plan = mod.build_plan_from_records(
            task, source_fields, target_fields, source_records, target_records, today=dt.date(2026, 6, 12)
        )
        self.assertEqual(plan.result.planned, 1)
        self.assertEqual(plan.rows, [["2026-06-11", "https://new.example/a"]])
        self.assertEqual(plan.result.target_latest_before, dt.date(2026, 6, 10))
        self.assertEqual(plan.result.source_latest, dt.date(2026, 6, 11))

    def test_build_plan_skips_when_checkpoint_field_missing(self):
        task = mod.SyncTask(
            name="国企招聘",
            source=mod.BaseRef("src", "tbl1", "view1"),
            target=mod.BaseRef("dst", "tbl2", "view2"),
            checkpoint_field="发布时间",
        )
        plan = mod.build_plan_from_records(task, {"标题": {"type": "text"}}, {"标题": {"type": "text"}}, [], [], dt.date(2026, 6, 12))
        self.assertEqual(plan.result.status, "skip")
        self.assertIn("缺少核对字段", plan.result.message)


if __name__ == "__main__":
    unittest.main()
