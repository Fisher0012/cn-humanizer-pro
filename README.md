# cn-humanizer-pro (v1.0.1)

中文原生「去AI味量化体检 + 人话改写」Agent Skill（零第三方依赖）。

## 核心优势
- **确定性 0–100 AI味量化体检**：精准检测中文高频 AI 套话（「不是…而是…」「赋能」「抓手」「是一把双刃剑」「总而言之」等）、句长均匀度（Burstiness）与模板化过渡结构。
- **零外部依赖原生解析**：纯 Python 标准库支持纯文本、`.md`、`.txt` 及原生 `.docx` Word 文档。
- **场景化改写复检闭环**：支持公众号（`wechat`）、小红书（`xhs`）、职场汇报（`work`）、学术（`academic`）四类语感改写，改前改后分数对比肉眼可见。

## 快速开始
```bash
python3 humanize_audit.py --text "总而言之，人工智能赋能内容创作是一把双刃剑，它不是替代人类，而是重塑工作流。" --style wechat
```

## 开源协议
MIT License
