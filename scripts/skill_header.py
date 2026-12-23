"""仓库技能头部的有限格式。只接受单行字符串和两空格缩进的 metadata。"""
import json
import re


def _string(raw):
    if raw.startswith('"'):
        value = json.loads(raw)
    elif raw.startswith("'"):
        if not re.fullmatch(r"'(?:[^']|'')*'", raw):
            raise ValueError("单引号未闭合或含多余内容")
        value = raw[1:-1].replace("''", "'")
    else:
        # 不猜测 YAML 隐式类型、标签、注释、集合或多行标量。
        if (not raw or raw[0] in "-?:,[]{}#&*!|>%@\x60" or re.search(r":(\s|$)|\s#", raw)
                or re.fullmatch(r"(?i:yes|no|on|off|true|false|null|~|[-+.]?\d.*|[+-]?\.(nan|inf))", raw)):
            raise ValueError("请使用明确的字符串，含歧义时用双引号")
        value = raw
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError("应为非空单行字符串")
    return value


def parse_frontmatter(text):
    match = re.match(r"^---\n(.*?)\n---(?:\n|$)", text, re.S)
    if not match:
        raise ValueError("缺少 frontmatter")
    fields = {}
    nested = False
    for number, line in enumerate(match[1].splitlines(), 2):
        if not line.strip():
            continue
        row = re.fullmatch(r"(  )?([a-zA-Z][\w-]*):(?: +(.*))?", line)
        if not row or (row[1] and not nested):
            raise ValueError(f"第 {number} 行头部格式或缩进错误")
        indent, key, raw = row.groups()
        dest = fields["metadata"] if indent else fields
        if key in dest:
            raise ValueError(f"第 {number} 行重复字段 {key}")
        if not indent:
            nested = key == "metadata"
            if nested:
                if raw:
                    raise ValueError("metadata 应为缩进字段")
                fields[key] = {}
                continue
        try:
            stripped = (raw or "").strip()
            if indent and key == "internal" and stripped in ("true", "false"):
                dest[key] = stripped == "true"
            else:
                dest[key] = _string(stripped)
        except ValueError as exc:
            raise ValueError(f"第 {number} 行 {key}：{exc}") from exc
    if fields.get("metadata") == {}:
        raise ValueError("metadata 不能为空")
    if not fields.get("name") or not 40 <= len(fields.get("description", "")) <= 1024:
        raise ValueError("需有 name 和 40 至 1024 字符的 description")
    return fields
