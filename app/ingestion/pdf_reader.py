from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_glm_ocr import GlmOcrRemoteOptions
from pypdf import PdfReader


@dataclass(slots=True)
class ExtractionResult:
    text: str
    extractor: str


class PdfTextExtractor:
    """Default PDF text extractor."""

    name = "pypdf"

    def extract(self, pdf_path: Path) -> ExtractionResult:
        reader = PdfReader(str(pdf_path))
        parts: list[str] = []
        for page in reader.pages:
            text = page.extract_text() or ""
            if text.strip():
                parts.append(text)
        return ExtractionResult(text="\n\n".join(parts).strip(), extractor=self.name)


class GlmOcrSdkExtractor:
    """Use the docling-glm-ocr SDK against an OpenAI-compatible endpoint."""

    name = "glm-ocr-sdk"

    def __init__(
        self,
        api_url: str,
        model_name: str,
        timeout_seconds: int = 600,
        scale: float = 2.5,
        max_concurrent_requests: int = 1,
        page_batch_size: int = 8,
    ) -> None:
        self.api_url = api_url
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds
        self.scale = scale
        self.max_concurrent_requests = max_concurrent_requests
        self.page_batch_size = max(1, page_batch_size)
        self.logger = logging.getLogger(__name__)

    def extract(self, pdf_path: Path) -> ExtractionResult:
        self.logger.info("verifying GLM-OCR SDK configuration")
        self.logger.info("OCR api_url=%s model=%s", self.api_url, self.model_name)
        self.logger.info("opening PDF %s with docling-glm-ocr", pdf_path)

        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = True
        pipeline_options.enable_remote_services = True
        pipeline_options.allow_external_plugins = True
        pipeline_options.ocr_options = GlmOcrRemoteOptions(
            api_url=self.api_url,
            model_name=self.model_name,
            timeout=float(self.timeout_seconds),
            scale=self.scale,
            max_concurrent_requests=self.max_concurrent_requests,
        )

        converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options),
            }
        )
        self.logger.info("GLM-OCR SDK pipeline initialized")

        reader = PdfReader(str(pdf_path))
        total_pages = len(reader.pages)

        chunks: list[str] = []
        for start_page in range(1, total_pages + 1, self.page_batch_size):
            end_page = min(start_page + self.page_batch_size - 1, total_pages)
            self.logger.info(
                "converting page range %s-%s of %s",
                start_page,
                end_page,
                total_pages,
            )
            result = converter.convert(pdf_path, page_range=(start_page, end_page))
            markdown = result.document.export_to_markdown().strip()
            self.logger.info(
                "received %s characters from SDK OCR for pages %s-%s",
                len(markdown),
                start_page,
                end_page,
            )
            if markdown:
                chunks.append(markdown)

        self.logger.info("GLM-OCR SDK extraction completed for %s", pdf_path.name)
        return ExtractionResult(text="\n\n".join(chunks).strip(), extractor=self.name)


class DeepseekOcrSdkExtractor(GlmOcrSdkExtractor):
    """Use the docling-glm-ocr SDK against a DeepSeek OCR-compatible endpoint."""

    name = "deepseek-ocr-sdk"

    def extract(self, pdf_path: Path) -> ExtractionResult:
        self.logger.info("verifying DeepSeek OCR SDK configuration")
        self.logger.info("OCR api_url=%s model=%s", self.api_url, self.model_name)
        self.logger.info("opening PDF %s with docling-deepseek-ocr", pdf_path)
        return super().extract(pdf_path)


def build_pdf_extractor(
    backend: str,
    ocr_api_url: str,
    ocr_model_name: str,
    ocr_timeout_seconds: int = 600,
    ocr_scale: float = 2.5,
    ocr_max_concurrent_requests: int = 1,
    ocr_page_batch_size: int = 8,
) -> PdfTextExtractor | GlmOcrSdkExtractor:
    backend_name = backend.lower().strip()
    if backend_name == "glm_ocr":
        return GlmOcrSdkExtractor(
            api_url=ocr_api_url,
            model_name=ocr_model_name,
            timeout_seconds=ocr_timeout_seconds,
            scale=ocr_scale,
            max_concurrent_requests=ocr_max_concurrent_requests,
            page_batch_size=ocr_page_batch_size,
        )
    if backend_name == "deepseek_ocr":
        return DeepseekOcrSdkExtractor(
            api_url=ocr_api_url,
            model_name=ocr_model_name,
            timeout_seconds=ocr_timeout_seconds,
            scale=ocr_scale,
            max_concurrent_requests=ocr_max_concurrent_requests,
            page_batch_size=ocr_page_batch_size,
        )
    return PdfTextExtractor()
