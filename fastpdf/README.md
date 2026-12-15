# 📄 fastpdf - Ultra-Fast PDF Toolkit for Python & Telegram Bots

1-line functions for PDF watermarking, watermark removal, formatting, compression, merging, locking, and text extraction.

## Install
```bash
pip install git+https://github.com/lelobhai2456/fastpdf.git
```

## Quick Usage
```python
import fastpdf

# 1. Text to PDF
fastpdf.text_to_pdf("Hello World!", "doc.pdf", title="My Document")

# 2. Add Watermark & Page Numbers
fastpdf.watermark("doc.pdf", "watermarked.pdf", text="CONFIDENTIAL")
fastpdf.page_numbers("watermarked.pdf", "numbered.pdf")

# 3. Remove Watermark
fastpdf.remove_watermark("watermarked.pdf", "clean.pdf", target_text="CONFIDENTIAL")

# 4. Compress, Lock, Unlock, Merge, Split
fastpdf.compress("doc.pdf", "small.pdf")
fastpdf.lock("doc.pdf", "locked.pdf", password="1234")
fastpdf.unlock("locked.pdf", "unlocked.pdf", password="1234")
fastpdf.merge(["a.pdf", "b.pdf"], "merged.pdf")
fastpdf.split("merged.pdf", 1, 2, "part.pdf")
```
