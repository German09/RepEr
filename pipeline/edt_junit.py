"""JUnit для статической проверки изменённых методов EDT."""
import re
import xml.etree.ElementTree as ET


def write_method_report(directory, commit, methods, messages=None):
    """Без результатов validate методы остаются пропущенными даже при таймауте."""
    sha = commit.sha
    suite = ET.Element("testsuite", name=f"EDT {commit.author} {sha[:10]}")
    properties = ET.SubElement(suite, "properties")
    for name, value in (("git.author", commit.author), ("git.commit", sha), ("git.author_date", commit.iso_date)):
        ET.SubElement(properties, "property", name=name, value=value)
    failed = skipped = 0
    for location, group in methods.items():
        for start, _, method in group:
            case = ET.SubElement(suite, "testcase", classname=f"EDT.{location}",
                                 name=f"{method['method']} [{sha[:10]}:{start}]", file=method["module"])
            properties = ET.SubElement(case, "properties")
            ET.SubElement(properties, "property", name="edt.method", value=method["method"])
            findings = (messages or {}).get((method["module"], start), ())
            if messages is not None:
                ET.SubElement(properties, "property", name="edt.findings", value=str(len(findings)))
                for category, count in method["category"].items():
                    ET.SubElement(properties, "property", name=f"edt.category.{category}", value=str(count))
            if messages is None:
                ET.SubElement(case, "skipped", message="Проверка EDT ещё не завершена")
                skipped += 1
            elif findings:
                failure = ET.SubElement(case, "failure", type="EDT", message=f"Замечаний EDT: {len(findings)}")
                # Защитить XML 1.0 от управляющих символов в сообщениях валидатора.
                failure.text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "�", "\n".join(findings))
                failed += 1
    suite.attrib.update(tests=str(len(suite.findall("testcase"))), failures=str(failed), errors="0", skipped=str(skipped))
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{sha}.xml"
    tmp = target.with_suffix(".tmp")
    ET.ElementTree(suite).write(tmp, encoding="utf-8", xml_declaration=True)
    tmp.replace(target)
