"""Extract business selection and form contracts from Git template blobs."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
from zipfile import ZipFile


BASES = {
    "main": "e2bdeb9df9cc7888383ef7afa28d5fbe94f29696",
    "p1": "3f17d311542e5704844c2e9e60dcd95a2d4c93ce",
}
TARGET = "9344c9f3b4195846ab0f0b05410b3901b13cee65"
TEMPLATE_PATH = re.compile(r"csucampuscraft-(?:user|admin)/src/main/resources/templates/.+\.html$")
EXPLICIT = frozenset(
    ("id", "name", "form", "action", "formaction", "method", "formmethod", "enctype", "formenctype",
     "th:id", "th:name", "th:form", "th:action", "th:formaction", "th:method", "th:formmethod",
     "th:field", "th:object")
)
FORM_PAYLOAD = frozenset(
    ("type", "th:type", "value", "th:value", "checked", "th:checked", "multiple", "th:multiple",
     "selected", "th:selected", "disabled", "th:disabled", "required", "th:required", "th:insert",
     "readonly", "th:readonly", "min", "max", "minlength", "maxlength", "pattern", "step",
     "th:attrappend", "th:attrprepend", "th:replace", "th:if", "th:unless", "th:each", "th:with")
)
FIELD_FRAGMENT_PATH = "csucampuscraft-user/src/main/resources/templates/account/addresses.html"
APPROVED_ADDRESS_LABEL_BEFORE = (
    "~{fragments/fields :: text('receiverPhone','receiverPhone','联系电话（必填，1–30 字符）',"
    "${addressForm.receiverPhone},${fieldErrors})}"
)
APPROVED_ADDRESS_LABEL_AFTER = APPROVED_ADDRESS_LABEL_BEFORE.replace("1–30", "5–30")
VOID = frozenset(("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param",
                 "source", "track", "wbr"))


def business_key(key):
    return ((key.startswith("data-") and not key.startswith("data-ef-")
             and key != "data-theme") or key in EXPLICIT)


def top_level_split(value):
    separators = []
    quote = ""
    stack = []
    previous = ""
    for idx, char in enumerate(value):
        if quote:
            if char == quote and previous != "\\":
                quote = ""
        elif char in "\"'":
            quote = char
        elif char in "({[":
            stack.append(char)
        elif char in ")}]" and stack:
            stack.pop()
        elif char == "," and not stack:
            separators.append(idx)
        previous = char
    boundaries = [-1, *separators, len(value)]
    return [value[left + 1:right].strip() for left, right in zip(boundaries, boundaries[1:])]


def attr_values(attrs):
    """Preserve templated data-* attributes independently of assignment order."""
    for key, val in attrs:
        if business_key(key):
            yield key, val
        elif key == "th:attr" and val:
            for pair in top_level_split(val):
                target, sep, exp = pair.partition("=")
                if sep and business_key(target.strip()):
                    yield "th:attr/" + target.strip(), exp.strip()


def name_bearing_control(attrs, selectors):
    return "th:fragment" in attrs or any(k in {"name", "th:name", "th:field", "form"}
                                         for k, _ in selectors)


class Contract(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.selectors = []
        self.forms = []
        self.form_fields = []
        self.complete_forms = []
        self.unscoped_form_controls = []

    def read_element(self, tag, attrs, close):
        attr = dict(attrs)
        selectors = tuple(sorted(attr_values(attrs)))
        form_context = next((context for _, context in reversed(self.stack) if context is not None), None)
        scope = form_context["scope"] if form_context is not None else None
        if tag == "form":
            scope = tuple(sorted((k, v) for k, v in attrs
                                 if k in {"action", "th:action", "method", "th:method", "enctype", "th:enctype"}))
            self.forms.append((tag, scope, self.getpos()[0]))
            form_context = {"scope": scope, "line": self.getpos()[0], "payload": []}
            self.complete_forms.append(form_context)
        if selectors:
            self.selectors.append((tag, scope, selectors, self.getpos()[0]))

        is_control = tag in {"input", "select", "textarea", "button", "option"}
        is_scoped_fragment = scope is not None and ("th:replace" in attr or "th:insert" in attr)
        if is_control or is_scoped_fragment:
            payload = (*selectors, *((k, v) for k, v in attrs if k in FORM_PAYLOAD))
            if tag in {"input", "select", "textarea"}:
                payload = (*payload, *((k, v) for k, v in attrs if k in
                                      {"th:fragment", "th:text", "th:min", "th:max", "th:step"}))
            item = (tag, scope, tuple(sorted(set(payload))), self.getpos()[0])
            if form_context is not None:
                self.form_fields.append(item)
                form_context["payload"].append(item)
            elif name_bearing_control(attr, selectors):
                self.unscoped_form_controls.append(item)

        if not close and tag not in VOID:
            self.stack.append((tag, form_context if tag == "form" else None))

    def handle_starttag(self, tag, attrs):
        self.read_element(tag, attrs, False)

    def handle_startendtag(self, tag, attrs):
        self.read_element(tag, attrs, True)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break


def parse(raw):
    contract = Contract()
    contract.feed(raw.decode("utf-8-sig"))
    contract.close()
    return contract


def record(row):
    if len(row) == 4:
        tag, scope, attrs, line = row
        return {"tag": tag, "form": scope, "attrs": attrs, "line": line}
    tag, props, line = row
    return {"tag": tag, "attrs": props, "line": line}


def differences(before, after):
    """Subset match by tag and form; consume one current element per baseline element."""
    available = list(after)
    missing = []
    for item in sorted(before, key=lambda el: -len(el[-2])):
        group, attrs, line = item[:-2], item[-2], item[-1]
        matches = [idx for idx, curr in enumerate(available)
                   if curr[:-2] == group and set(attrs) <= set(curr[-2])]
        if not matches:
            missing.append(record(item))
            continue
        index = min(matches, key=lambda i: len(available[i][-2]))
        del available[index]
    return missing, [record(item) for item in available]


def approved_label_check(path, missing, after):
    """Verify exact D3 copy-only diff. Route, name, value and error bindings stay literal."""
    if path != FIELD_FRAGMENT_PATH:
        return [], missing
    accepted = []
    remaining = []
    for row in missing:
        scope = (("method", "post"), ("th:action", "@{/account/addresses}"))
        match = next((record(candidate) for candidate in after
                      if candidate[:2] == ("th:block", scope) and
                      candidate[2] == (("th:replace", APPROVED_ADDRESS_LABEL_AFTER),)), None)
        if row["form"] == scope and row["tag"] == "th:block" and row["attrs"] == (
                ("th:replace", APPROVED_ADDRESS_LABEL_BEFORE),) and match:
            accepted.append({"baseline": row, "target": match,
                             "reason": "Approved D3 feedback copy, phone field binding literal unchanged"})
        else:
            remaining.append(row)
    return accepted, remaining


def scoped_payload_fingerprints(view, allow_label_change=False):
    def fingerprint(form):
        rows=[]
        for tag, scope, attrs, _ in form["payload"]:
            if allow_label_change:
                attrs = tuple((key, APPROVED_ADDRESS_LABEL_BEFORE if key == "th:replace" and
                               value == APPROVED_ADDRESS_LABEL_AFTER else value) for key, value in attrs)
            rows.append((tag, attrs))
        return tuple(rows)
    return Counter((form["scope"], fingerprint(form)) for form in view.complete_forms)


def ordered_payload_difference(baseline, target):
    """Keep original control sequence inside one form occurrence and allow added fields."""
    free = [(scope, props) for (scope, props), copies in target.items() for _ in range(copies)]
    lost = []
    extensions = []
    for (scope, old), copies in sorted(baseline.items(), key=lambda item: -len(item[0][1])):
        for _ in range(copies):
            best = None
            for index, (curr_scope, curr) in enumerate(free):
                if scope != curr_scope:
                    continue
                old_index = 0
                extras = []
                for item in curr:
                    if old_index < len(old) and item == old[old_index]:
                        old_index += 1
                    else:
                        extras.append(item)
                if old_index == len(old) and (best is None or len(extras) < len(best[1])):
                    best = (index, extras)
            if best is None:
                lost.append({"scope": scope, "controlCount": len(old)})
                continue
            if best[1]:
                extensions.append({"scope": scope, "addedPayload": best[1]})
            del free[best[0]]
    return lost, extensions


def destructured(one):
    result = Counter()
    for tag, scope, attrs, _ in one.selectors:
        for key, value in attrs:
            result[(tag, key, value)] += 1
    return result


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo)


def template_set(repo, rev):
    paths = git(repo, "ls-tree", "-r", "--name-only", "-z", rev).decode().strip("\0").split("\0")
    return {p: git(repo, "show", rev + ":" + p) for p in paths if TEMPLATE_PATH.fullmatch(p)}


def compare(base, current):
    result = []
    for name, raw in base.items():
        a = parse(raw)
        b = parse(current[name]) if name in current else Contract()
        missing_selectors, _ = differences(a.selectors, b.selectors)
        missing_forms, added_forms = differences(a.forms, b.forms)
        missing_fields, _ = differences(a.form_fields, b.form_fields)
        accepted, unexpected_fields = approved_label_check(name, missing_fields, b.form_fields)
        original_fingerprints = scoped_payload_fingerprints(a)
        current_fingerprints = scoped_payload_fingerprints(b, bool(accepted))
        scoped_payloads_changed = original_fingerprints - current_fingerprints
        payload_lost, payload_extensions = ordered_payload_difference(original_fingerprints, current_fingerprints)
        standalone_lost, _ = differences(a.unscoped_form_controls, b.unscoped_form_controls)
        remaining = destructured(a) - destructured(b)
        result.append({
            "path": name,
            "baselineTemplateSha256": digest(raw),
            "targetTemplateSha256": digest(current[name]) if name in current else None,
            "baselineSelectorElements": len(a.selectors),
            "baselineSelectorAttributes": sum(len(row[-2]) for row in a.selectors),
            "baselineForms": len(a.forms),
            "baselineFormFieldsAndFragments": len(a.form_fields),
            "strictSelectorElementsMissingOrChanged": missing_selectors,
            "attributeAtomsMissingOrChanged": [{"tag": t, "attribute": k, "value": v, "count": n}
                                              for (t, k, v), n in remaining.items()],
            "formsMissingOrChanged": missing_forms,
            "formFieldsMissingOrChanged": missing_fields,
            "formFieldUnapprovedChanges": unexpected_fields,
            "approvedFormFieldPresentationChanges": accepted,
            "strictFormPayloadsMissingOrChanged": [{"form": form, "count": count}
                                                    for (form, _), count in scoped_payloads_changed.items()],
            "formsWhereOriginalPayloadNotPreserved": payload_lost,
            "formsExtendedWithAdditionalPayload": payload_extensions,
            "unscopedFormControlsMissingOrChanged": standalone_lost,
            "additionalForms": added_forms,
        })
    tot = {}
    for key in ("baselineSelectorElements", "baselineSelectorAttributes", "baselineForms",
                "baselineFormFieldsAndFragments"):
        tot[key] = sum(x[key] for x in result)
    for key in ("strictSelectorElementsMissingOrChanged", "formsMissingOrChanged",
                "formFieldsMissingOrChanged", "formFieldUnapprovedChanges", "approvedFormFieldPresentationChanges",
                "strictFormPayloadsMissingOrChanged", "formsWhereOriginalPayloadNotPreserved",
                "formsExtendedWithAdditionalPayload", "unscopedFormControlsMissingOrChanged", "additionalForms"):
        tot[key] = sum(len(x[key]) for x in result)
    tot["attributeAtomsMissingOrChanged"] = sum(
        sum(x["count"] for x in row["attributeAtomsMissingOrChanged"]) for row in result
    )
    return {"templates": len(base), "totals": tot, "files": result,
            "newTemplates": sorted(set(current) - set(base))}


def jar_templates(jar_dir, current, repo):
    check = {}
    for kind in ("user", "admin"):
        name = f"csucampuscraft-{kind}-0.0.1-SNAPSHOT.jar"
        jar = jar_dir / name
        prefix = f"csucampuscraft-{kind}/src/main/resources/"
        relative = {p[len(prefix):]: expected for p, expected in current.items() if p.startswith(prefix)}
        with ZipFile(jar) as bundle:
            contents = {p.removeprefix("BOOT-INF/classes/"): bundle.read(p) for p in bundle.namelist()
                        if p.startswith("BOOT-INF/classes/templates/") and p.endswith(".html")}
        common = relative.keys() & contents.keys()
        unexpected_bytes = [p for p in sorted(common)
                            if contents[p].replace(b"\r\n", b"\n") != relative[p].replace(b"\r\n", b"\n")]
        expected_raw_changed = [p for p in sorted(common) if contents[p] != relative[p]]
        not_worktree = [p for p in sorted(common) if contents[p] != (repo / (prefix + p)).read_bytes()]
        check[kind] = {
            "jarName": name, "jarSha256": digest(jar.read_bytes()),
            "templateCount": len(contents), "rawGitBlobEqualityCount": len(common) - len(expected_raw_changed),
            "rawWorktreeEqualityCount": len(common) - len(not_worktree),
            "worktreeRawMismatches": not_worktree,
            "onlyLineEndingDifferencesAfterNormalization": [p for p in expected_raw_changed
                                                           if p not in unexpected_bytes],
            "gitTemplateMismatchesAfterNormalization": unexpected_bytes,
            "templatesMissingInJar": sorted(relative.keys() - contents.keys()),
            "unexpectedJarTemplates": sorted(contents.keys() - relative.keys())
        }
    return check


def main():
    args = argparse.ArgumentParser()
    args.add_argument("repo", type=Path)
    args.add_argument("dest", type=Path)
    args.add_argument("--target", default=TARGET)
    args.add_argument("--worktree", action="store_true")
    args.add_argument("--jars", type=Path)
    options = args.parse_args()
    curr = template_set(options.repo, options.target)
    if options.worktree:
        curr = {p: (options.repo / p).read_bytes() for p in curr}
    result = {"targetSha": options.target, "targetKind": "worktree" if options.worktree else "git-tree",
              "targetTemplateCount": len(curr), "method": "Tag+attribute subset with same form "
              "scope and multiplicity, separate atom counts, form method/action and ordered fields "
              "within each form instance with explicit approved label difference",
              "baselines": {}}
    for name, ref in BASES.items():
        out = compare(template_set(options.repo, ref), curr)
        out["sha"] = ref
        result["baselines"][name] = out
        print(name, json.dumps(out["totals"], ensure_ascii=False))
        for file in out["files"]:
            keys = ["strictSelectorElementsMissingOrChanged", "attributeAtomsMissingOrChanged",
                    "formsMissingOrChanged", "formFieldsMissingOrChanged"]
            if any(file[k] for k in keys):
                print(file["path"], {k: len(file[k]) for k in keys})
    selectors_ok = all(not item["totals"][key] for item in result["baselines"].values()
                       for key in ("strictSelectorElementsMissingOrChanged", "formsMissingOrChanged",
                                   "formFieldUnapprovedChanges", "attributeAtomsMissingOrChanged",
                                   "formsWhereOriginalPayloadNotPreserved", "unscopedFormControlsMissingOrChanged"))
    if options.jars is not None:
        result["bundledTemplates"] = jar_templates(options.jars, curr, options.repo)
        jar_errors = ("gitTemplateMismatchesAfterNormalization", "worktreeRawMismatches",
                      "templatesMissingInJar", "unexpectedJarTemplates")
        selectors_ok &= all(not item[k] for item in result["bundledTemplates"].values() for k in jar_errors)
    result["overall"] = "PASS" if selectors_ok else "FAIL"
    options.dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
                           newline="\n")
    return 0 if selectors_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

