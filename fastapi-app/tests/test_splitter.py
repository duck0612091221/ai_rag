from app.services.chunking.splitter import split_child_blocks, split_parent_blocks, RawChunk


def make_sections():
    return [
        {
            "heading": "显卡规格",
            "level": 1,
            "page": 1,
            "text": "RTX-4090 配备 24GB GDDR6X 显存。Boost 频率 2.52GHz。支持 DLSS 3 帧生成。",
        }
    ]


def test_parent_blocks_carry_heading():
    parents = split_parent_blocks(make_sections(), 800)
    assert len(parents) >= 1
    assert parents[0].heading_path == ["显卡规格"]
    assert parents[0].page == 1


def test_child_blocks_have_parent_link_via_chunker():
    from app.services.chunking.chunker import build_chunks

    chunks = build_chunks("doc_test", make_sections())
    parents = [c for c in chunks if c.level == "parent"]
    children = [c for c in chunks if c.level == "child"]
    assert len(parents) >= 1
    assert len(children) >= 1
    for child in children:
        assert child.parent_id in [p.chunk_id for p in parents]


def test_child_overlap_not_empty():
    parent = RawChunk(
        content="第一句话讲显卡。第二句话讲显存。第三句话讲供电。第四句话讲散热。",
        heading_path=["测试"],
        page=1,
        source_type="text",
    )
    children = split_child_blocks(parent, 300, 60)
    assert len(children) >= 1
