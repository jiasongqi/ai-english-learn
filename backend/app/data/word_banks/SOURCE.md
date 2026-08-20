# 词库来源

四级 / 六级 JSON 由 `backend/scripts/build_word_banks.py` 从
[KyleBing/english-vocabulary](https://github.com/KyleBing/english-vocabulary)
的乱序 txt 词表转换而来，仅用于学习出题，不是教育部官方完整大纲扫描件。

重新生成：

```bash
python backend/scripts/build_word_banks.py
```
