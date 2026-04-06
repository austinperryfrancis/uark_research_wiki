# Test Scripts

Use these scripts to validate the pipeline one stage at a time on a single PDF.

## Stage Order

0. `00_ocr_preflight.py`
1. `01_pdf_to_md.py`
2. `02_metadata.py`
3. `03_analysis.py`
4. `04_full_pipeline.py`

## Typical Flow

```powershell
python test_scripts/00_ocr_preflight.py
python test_scripts/01_pdf_to_md.py --pdf "C:\path\to\paper.pdf"
python test_scripts/02_metadata.py --input test_scripts\artifacts\paper.md
python test_scripts/03_analysis.py --input test_scripts\artifacts\paper.md --metadata test_scripts\artifacts\paper.metadata.json
python test_scripts/04_full_pipeline.py --pdf "C:\path\to\paper.pdf"
```

The scripts write outputs into `test_scripts/artifacts/`.
Place the local PDF fixture in `test_scripts/input/`.
