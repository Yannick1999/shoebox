"""OCR pipeline — Pillow preprocessing + Tesseract + tolerant extraction.

The whole strategy is: cheap-first (Tesseract handles 4/5 receipts cleanly),
fail safely on the rest by emitting an Anomaly rather than a fabricated total.
"""
