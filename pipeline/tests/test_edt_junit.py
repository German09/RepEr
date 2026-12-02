import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from efgen.gitutil import Commit
from edt_junit import write_method_report


class MethodReportTest(unittest.TestCase):
    def test_pending_replaced_by_pass_and_failure(self):
        module = "CommonModules/Test/Module.bsl"
        commit = Commit("abc", "Тест", "Иван", "2026-12-02", "2026-12-02T18:00:00+03:00")
        methods = {"ОбщийМодуль.Test.Модуль": [
            (1, 4, {"module": module, "method": "БезЗамечаний", "category": {}}),
            (5, 9, {"module": module, "method": "СПроверкой", "category": {"Стиль": 2}}),
        ]}
        messages = {(module, 5): ["строка 5 | RuleA: x < y & z", "строка 8 | RuleB: текст\x01"]}
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            target = directory / "abc.xml"
            write_method_report(directory, commit, methods)
            self.assertEqual(len(ET.parse(target).findall(".//skipped")), 2)
            write_method_report(directory, commit, methods, messages)
            suite = ET.parse(target).getroot()
            self.assertEqual((suite.get("tests"), suite.get("failures"), suite.get("skipped")), ("2", "1", "0"))
            clean, flagged = suite.findall("testcase")
            self.assertIsNone(clean.find("failure"))
            for node, key, value in ((suite, "git.author", commit.author), (suite, "git.commit", commit.sha),
                                     (suite, "git.author_date", commit.iso_date), (clean, "edt.findings", "0"),
                                     (flagged, "edt.findings", "2"), (flagged, "edt.category.Стиль", "2"),
                                     (flagged, "edt.method", "СПроверкой")):
                self.assertEqual(node.find(f"properties/property[@name='{key}']").get("value"), value)
            self.assertEqual(flagged.get("file"), module)
            self.assertEqual(flagged.find("failure").text, "\n".join(messages[module, 5]).replace("\x01", "�"))
