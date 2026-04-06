# Test Script Commands

## 0. OCR Preflight

```powershell
python test_scripts/00_ocr_preflight.py
```

## 1. PDF to Markdown

```powershell
python test_scripts/01_pdf_to_md.py --pdf "C:\Users\apf006\Documents\Paper Wiki\test_scripts\input\Human Capital Reallocation and Agglomeration of Innovation_ Evidence from Technological Breakthroughs.pdf"
```

## 2. Metadata Extraction

```powershell
python test_scripts/02_metadata.py --pdf "C:\Users\apf006\Documents\Paper Wiki\test_scripts\input\Human Capital Reallocation and Agglomeration of Innovation_ Evidence from Technological Breakthroughs.pdf"
```

## 3. Paper Analysis

```powershell
python test_scripts/03_analysis.py --pdf "C:\Users\apf006\Documents\Paper Wiki\test_scripts\input\Human Capital Reallocation and Agglomeration of Innovation_ Evidence from Technological Breakthroughs.pdf"
```

## 4. Full Pipeline

```powershell
python test_scripts/04_full_pipeline.py --pdf "C:\Users\apf006\Documents\Paper Wiki\test_scripts\input\Human Capital Reallocation and Agglomeration of Innovation_ Evidence from Technological Breakthroughs.pdf"
```
