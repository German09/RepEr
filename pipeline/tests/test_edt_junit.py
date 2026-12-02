import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from edt_junit import write_method_report


class MethodReportTest(unittest.TestCase):
    def test_pending_replaced_by_pass_and_failure(self):
        module = "CommonModules/Test/Module.bsl"
        methods = {"ОбщийМодуль.Test.Модуль": [
            (1, 4, {"module": module, "method": "БезЗамечаний"}),
            (5, 9, {"module": module, "method": "СПроверкой"}),
        ]}
        messages = {(module, 5): ["строка 5 | RuleA: x < y & z", "строка 8 | RuleB: текст\x01"]}
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            target = directory / "abc.xml"
            write_method_report(directory, "abc", methods)
            self.assertEqual(len(ET.parse(target).findall(".//skipped")), 2)
            write_method_report(directory, "abc", methods, messages)
            suite = ET.parse(target).getroot()
            self.assertEqual((suite.get("tests"), suite.get("failures"), suite.get("skipped")), ("2", "1", "0"))
            clean, flagged = suite.findall("testcase")
            self.assertEqual(len(clean), 0)
            self.assertEqual(flagged.get("file"), module)
            self.assertEqual(flagged.find("failure").text, "\n".join(messages[module, 5]).replace("\x01", "�"))
