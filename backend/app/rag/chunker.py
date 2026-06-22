"""语义分块器 —— Markdown 标题层级 + QA 配对 + 边界感知 + 元数据注入

策略优先级:
  1. 按 ## 一级标题 → 确定粗粒度章节范围内
  2. 在章节内按 ### Q编号 → 细粒度分割
  3. Q 与 A 强制合并（Q&A 整体搜索语义完整度最高）
  4. 无标题的段落按句号/换行感知边界分割
  5. 注入父标题作为元数据前缀（检索时保留层级上下文）
"""
import re


def chunk_text(content: str, chunk_size: int = 800, min_chunk_size: int = 40) -> list[dict]:
    """
    返回 [{"text": "...", "metadata": {...}}, ...]
    每个 chunk 包含 text（带上下文前缀）和 metadata（原始层级信息）
    """
    # Step 1: 按 ## 一级标题分割章节
    lines = content.split("\n")
    sections = _split_by_h2(lines)

    chunks: list[dict] = []
    for section_title, section_lines in sections:
        section_chunks = _chunk_section(section_title, section_lines, chunk_size, min_chunk_size)
        chunks.extend(section_chunks)

    return chunks


def _split_by_h2(lines: list[str]) -> list[tuple[str, list[str]]]:
    """按 ## 标题分割文档为多个章节"""
    sections: list[tuple[str, list[str]]] = []
    current_title = ""
    current_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        # 匹配 ## 开头的一级标题（排除 ### 和 ####）
        if re.match(r"^## [^#]", stripped):
            if current_lines:
                sections.append((current_title, current_lines))
            current_title = stripped.lstrip("#").strip()
            current_lines = [line]
        else:
            if current_title or stripped:  # 跳过开头空白
                current_lines.append(line)

    if current_lines:
        sections.append((current_title, current_lines))

    return sections


def _chunk_section(
    section_title: str, lines: list[str], chunk_size: int, min_size: int
) -> list[dict]:
    """在一个章节内，按 ### Q编号 + 边界感知分割"""
    # 合并行，保留换行
    raw = "\n".join(lines)
    # 按 ### 标题切分子块
    sub_blocks = _split_by_h3(raw, section_title)

    chunks: list[dict] = []
    buffer_text = ""
    buffer_meta: dict = {}

    for meta, text in sub_blocks:
        # 太短的块合并到 buffer
        if len(text) < min_size and buffer_text:
            buffer_text += "\n" + text
            continue

        # 清空 buffer
        if buffer_text:
            if len(buffer_text) < min_size:
                # buffer 太短，和当前块合并
                text = buffer_text + "\n" + text
            else:
                chunks.append(_make_chunk(buffer_text, buffer_meta, section_title))
            buffer_text = ""
            buffer_meta = {}

        # 当前块太长 → 在句子边界切
        if len(text) > chunk_size:
            sub_chunks = _split_by_sentence(text, chunk_size)
            for sc, sc_meta in sub_chunks:
                chunks.append(_make_chunk(sc, {**meta, **sc_meta}, section_title))
        else:
            buffer_text = text
            buffer_meta = meta

    # 残留 buffer
    if buffer_text:
        chunks.append(_make_chunk(buffer_text, buffer_meta, section_title))

    return chunks


def _split_by_h3(raw: str, parent_title: str) -> list[tuple[dict, str]]:
    """按 ### Q编号 分割，识别 Q+A 配对"""
    # 按 ### 分割
    parts = re.split(r"\n(?=### )", raw)
    blocks: list[tuple[dict, str]] = []

    for part in parts:
        part = part.strip()
        if not part:
            continue

        # 提取标题信息
        meta: dict = {}

        # 匹配 ### Q\d+：xxx 格式
        q_match = re.match(r"###\s+(Q\d+[：:].+)", part)
        if q_match:
            meta["type"] = "qa"
            meta["question"] = q_match.group(1).strip()

        # 匹配 ### 其他标题
        h3_match = re.match(r"###\s+(.+)", part)
        if h3_match and not q_match:
            meta["type"] = "subsection"
            meta["title"] = h3_match.group(1).strip()

        # QA 配对：如果当前块包含 Q 且后面有 A：开头的段落，确保它们在同一个 chunk 里
        # 这种情况通常已经因为是一起切分而在一起，不需要额外处理
        # 但如果 Q 和 A 之间被 ### 隔开了（不太可能），这里做一个简单检测
        if meta.get("type") == "qa" and re.search(r"(\n|^)A[：:]", part):
            meta["has_answer"] = True

        blocks.append((meta, part))

    return blocks


def _split_by_sentence(text: str, max_size: int) -> list[tuple[str, dict]]:
    """在句号/换行处分割长文本（边界感知 + 回退查找）"""
    chunks: list[tuple[str, dict]] = []
    start = 0
    n = len(text)

    while start < n:
        end = min(start + max_size, n)

        if end < n:
            # 回退到最近的句子边界
            search_end = max(start + int(max_size * 0.5), start + 1)
            found = False
            for i in range(end, search_end - 1, -1):
                if text[i] in "。！？\n":
                    end = i + 1
                    found = True
                    break
            # 退而求其次，找逗号/分号
            if not found:
                for i in range(end, search_end - 1, -1):
                    if text[i] in "，、；）)":
                        end = i + 1
                        break

        chunk = text[start:end].strip()
        if chunk:
            chunks.append((chunk, {}))
        start = end

    return chunks


def _make_chunk(text: str, meta: dict, section_title: str) -> dict:
    """组装最终 chunk：注入父标题上下文前缀 + 存储元数据"""
    # 构建上下文前缀（帮助向量检索定位）
    prefix_parts = [section_title] if section_title else []
    if meta.get("question"):
        prefix_parts.append(meta["question"])
    prefix = " > ".join(prefix_parts) if prefix_parts else ""
    prefixed_text = f"[{prefix}]\n{text}" if prefix else text

    return {
        "text": prefixed_text,
        "metadata": {
            "section": section_title,
            "type": meta.get("type", "paragraph"),
            "question": meta.get("question", ""),
            "has_answer": meta.get("has_answer", False),
        },
    }
