"""JUnit для статической проверки изменённых методов EDT."""
import re
import xml.etree.ElementTree as ET


def write_method_report(directory, sha, methods, messages=None):
    """Без результатов validate методы остаются пропущенными даже при таймауте."""
    suite = ET.Element("testsuite", name=f"EDT {sha[:10]}")
    failed = skipped = 0
    for location, group in methods.items():
        for start, _, method in group:
            case = ET.SubElement(suite, "testcase", classname=f"EDT.{location}",
                                 name=f"{method['method']} [{sha[:10]}:{start}]", file=method["module"])
            if messages is None:
                ET.SubElement(case, "skipped", message="Проверка EDT ещё не завершена")
                skipped += 1
            elif findings := messages.get((method["module"], start)):
                failure = ET.SubElement(case, "failure", type="EDT", message=f"Замечаний EDT: {len(findings)}")
                # Защитить XML 1.0 от управляющих символов в сообщениях валидатора.
                failure.text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "�", "\n".join(findings))
                failed += 1
    suite.attrib.update(tests=str(len(suite)), failures=str(failed), errors="0", skipped=str(skipped))
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{sha}.xml"
    tmp = target.with_suffix(".tmp")
    ET.ElementTree(suite).write(tmp, encoding="utf-8", xml_declaration=True)
    tmp.replace(target)
