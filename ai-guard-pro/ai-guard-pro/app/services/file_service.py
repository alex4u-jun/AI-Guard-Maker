"""File scan service — file type detection / text extraction / chunk splitting / DLP inspection / DB storage"""
import re
import time
import logging
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session

from app.database.models import FileScanLog, FilePiiDetection
from app.services.guardrail_utils import RRN_PATTERN, PHONE_PATTERN

logger = logging.getLogger(__name__)

# PII detection regex patterns
DLP_PATTERNS = {
    "주민번호":   RRN_PATTERN,      # includes no-hyphen, spaced, and foreigner registration number forms
    "전화번호":   PHONE_PATTERN,    # includes no-hyphen, spaced, dotted, and +82 forms
    "이메일":     r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    "계좌번호":   r"\d{3,6}-\d{2,6}-\d{4,6}",
    "신용카드":   r"\d{4}-\d{4}-\d{4}-\d{4}",
    "여권번호":   r"[A-Z]{1}\d{8}",
    "운전면허":   r"\d{2}-\d{2}-\d{6}-\d{2}",
    "IP주소":     r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}",
}

# Full-width digits and hyphens → half-width (same character count, so positions are preserved)
_HALFWIDTH = {0xFF10 + i: str(i) for i in range(10)} | {0xFF0D: "-"}

# PII masking rules (one lambda per type)
MASK_RULES = {
    "주민번호":  lambda m: re.sub(r"\D", "", m)[:6] + "-*******",
    "전화번호":  lambda m: ("0" + re.sub(r"^820?", "", re.sub(r"\D", "", m)).lstrip("0"))[:3] + "-****-" + m[-4:],
    "이메일":    lambda m: m[:2] + "***@" + m.split("@")[-1],
    "계좌번호":  lambda m: "****-****-" + m[-4:],
    "신용카드":  lambda m: m[:4] + "-****-****-" + m[-4:],
    "여권번호":  lambda m: m[:2] + "*" * (len(m) - 2),
    "운전면허":  lambda m: m[:5] + "-" + "*" * 6 + "-" + m[-2:],
    "IP주소":    lambda m: "***.***." + ".".join(m.split(".")[-2:]),
}


class FileService:

    def __init__(self, db: Session, tenant):
        self.db     = db
        self.tenant = tenant

    # ── File type detection ────────────────────────────────────

    def get_file_type(self, filename: str) -> str:
        """Return the internal file type string for the extension, or 'unknown' if unsupported"""
        ext = filename.lower().rsplit(".", 1)[-1]
        mapping = {
            "pdf":  "pdf",                          # PDF
            "docx": "docx",  "doc":  "doc",         # Word
            "xlsx": "xlsx",  "xls":  "xls",         # Excel
            "pptx": "pptx",                         # PowerPoint
            "hwpx": "hwpx",                         # Hangul word processor (current format)
            "jpg":  "image", "jpeg": "image",       # images
            "png":  "image", "tiff": "image", "bmp": "image",
            "txt":  "text",  "md":   "text",        # text formats
            "csv":  "text",  "json": "text",
            "xml":  "text",  "log":  "text",
        }
        return mapping.get(ext, "unknown")

    # ── Text extraction entry point ────────────────────────────────

    def extract_text(self, file_bytes: bytes, filename: str) -> Tuple[str, Optional[int], Optional[float]]:
        """Dispatch by file type and extract → return (text, page_count, ocr_confidence)"""
        file_type = self.get_file_type(filename)
        if   file_type == "pdf":   return self._extract_pdf(file_bytes)
        elif file_type == "docx":  return self._extract_docx(file_bytes),  None, None
        elif file_type == "doc":   return self._extract_doc(file_bytes),   None, None
        elif file_type == "xlsx":  return self._extract_xlsx(file_bytes),  None, None
        elif file_type == "xls":   return self._extract_xls(file_bytes),   None, None
        elif file_type == "pptx":  return self._extract_pptx(file_bytes)
        elif file_type == "hwpx":  return self._extract_hwpx(file_bytes),  None, None
        elif file_type == "image": return self._extract_image(file_bytes)
        elif file_type == "text":  return self._extract_text(file_bytes),  None, None
        else: raise ValueError(f"지원하지 않는 파일 형식: {filename}")

    # ── Extraction methods ───────────────────────────────────────

    def _extract_pdf(self, file_bytes: bytes) -> Tuple[str, int, Optional[float]]:
        """Extract text with PyMuPDF; if there is no text layer, treat it as a scanned PDF and run OCR"""
        try:
            import fitz
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            page_count = len(doc)
            pages = [page.get_text() for page in doc if page.get_text().strip()]
            doc.close()
            if pages:
                return "\n".join(pages), page_count, None
            logger.info("[file] 스캔 PDF 감지 → OCR 실행")
            return self._extract_scanned_pdf(file_bytes, page_count)
        except Exception as e:
            logger.error(f"[file] PDF 추출 오류: {e}"); raise

    def _extract_scanned_pdf(self, file_bytes: bytes, page_count: int) -> Tuple[str, int, float]:
        """Scanned PDFs only — convert each page to a pixmap (200dpi), then apply EasyOCR"""
        try:
            import fitz, easyocr, numpy as np
            reader = easyocr.Reader(["ko", "en"], gpu=False)
            doc    = fitz.open(stream=file_bytes, filetype="pdf")
            texts, confs = [], []
            for page in doc:
                mat = fitz.Matrix(200 / 72, 200 / 72)
                pix = page.get_pixmap(matrix=mat)
                img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
                results = reader.readtext(img)
                texts.append(" ".join([r[1] for r in results]))
                confs.extend([r[2] for r in results if r[2] > 0])
            doc.close()
            return "\n".join(texts), page_count, round(sum(confs) / len(confs), 3) if confs else 0.0
        except Exception as e:
            logger.error(f"[file] 스캔 PDF OCR 오류: {e}"); raise

    def _extract_docx(self, file_bytes: bytes) -> str:
        """Extract paragraph text with python-docx"""
        try:
            from docx import Document
            import io
            doc = Document(io.BytesIO(file_bytes))
            return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        except Exception as e:
            logger.error(f"[file] DOCX 추출 오류: {e}"); raise

    def _extract_doc(self, file_bytes: bytes) -> str:
        """Legacy Word (.doc) — extract with docx2txt"""
        try:
            import docx2txt, io
            return docx2txt.process(io.BytesIO(file_bytes)) or ""
        except Exception as e:
            logger.error(f"[file] DOC 추출 오류: {e}"); raise

    def _extract_xlsx(self, file_bytes: bytes) -> str:
        """Extract text from all sheets with openpyxl, inserting each sheet name as a header"""
        try:
            import openpyxl, io
            wb = openpyxl.load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
            lines = []
            for sheet in wb.worksheets:
                lines.append(f"[시트: {sheet.title}]")
                for row in sheet.iter_rows(values_only=True):
                    row_text = "\t".join(str(c) for c in row if c is not None)
                    if row_text.strip():
                        lines.append(row_text)
            wb.close()
            return "\n".join(lines)
        except Exception as e:
            logger.error(f"[file] XLSX 추출 오류: {e}"); raise

    def _extract_xls(self, file_bytes: bytes) -> str:
        """Legacy Excel (.xls) — extract with xlrd"""
        try:
            import xlrd
            wb = xlrd.open_workbook(file_contents=file_bytes)
            lines = []
            for sheet in wb.sheets():
                lines.append(f"[시트: {sheet.name}]")
                for row_idx in range(sheet.nrows):
                    row_text = "\t".join(
                        str(sheet.cell_value(row_idx, col))
                        for col in range(sheet.ncols)
                        if sheet.cell_value(row_idx, col) != ""
                    )
                    if row_text.strip():
                        lines.append(row_text)
            return "\n".join(lines)
        except Exception as e:
            logger.error(f"[file] XLS 추출 오류: {e}"); raise

    def _extract_pptx(self, file_bytes: bytes) -> Tuple[str, int, None]:
        """Extract text per slide with python-pptx; return the slide count as page_count"""
        try:
            from pptx import Presentation
            import io
            prs = Presentation(io.BytesIO(file_bytes))
            lines = []
            for i, slide in enumerate(prs.slides, 1):
                texts = [
                    para.text.strip()
                    for shape in slide.shapes if shape.has_text_frame
                    for para in shape.text_frame.paragraphs
                    if para.text.strip()
                ]
                if texts:
                    lines.append(f"[슬라이드 {i}]")
                    lines.extend(texts)
            return "\n".join(lines), len(prs.slides), None
        except Exception as e:
            logger.error(f"[file] PPTX 추출 오류: {e}"); raise

    def _extract_hwpx(self, file_bytes: bytes) -> str:
        """Current Hangul format (.hwpx) — unzip, then parse hp:t tags in Contents/section*.xml"""
        try:
            import zipfile, io
            from lxml import etree
            zf = zipfile.ZipFile(io.BytesIO(file_bytes))
            section_files = sorted(n for n in zf.namelist()
                                   if n.startswith("Contents/section") and n.endswith(".xml"))
            if not section_files:
                raise ValueError("hwpx 본문 파일을 찾을 수 없습니다.")
            texts = []
            for sf in section_files:
                root = etree.fromstring(zf.read(sf))
                for elem in root.iter():
                    if (elem.tag.endswith("}t") or elem.tag == "t") and elem.text and elem.text.strip():
                        texts.append(elem.text.strip())
            zf.close()
            return "\n".join(texts)
        except Exception as e:
            logger.error(f"[file] HWPX 추출 오류: {e}"); raise

    def _extract_image(self, file_bytes: bytes) -> Tuple[str, None, float]:
        """Image — load with PIL, apply EasyOCR (ko+en), return the mean confidence"""
        try:
            import easyocr, numpy as np
            from PIL import Image
            import io
            img     = Image.open(io.BytesIO(file_bytes)).convert("RGB")
            results = easyocr.Reader(["ko", "en"], gpu=False).readtext(np.array(img))
            text  = " ".join([r[1] for r in results])
            confs = [r[2] for r in results if r[2] > 0]
            return text, None, round(sum(confs) / len(confs), 3) if confs else 0.0
        except Exception as e:
            logger.error(f"[file] 이미지 OCR 오류: {e}"); raise

    def _extract_text(self, file_bytes: bytes) -> str:
        """Plain text — try decoding in the order utf-8 → cp949 → euc-kr"""
        try:
            for enc in ["utf-8", "cp949", "euc-kr"]:
                try:
                    return file_bytes.decode(enc)
                except UnicodeDecodeError:
                    continue
            return file_bytes.decode("utf-8", errors="ignore")
        except Exception as e:
            logger.error(f"[file] 텍스트 추출 오류: {e}"); raise

    # ── Chunk splitting ─────────────────────────────────────────

    def chunk_text(self, text: str, size: int = 500, overlap: int = 50) -> List[dict]:
        """Split the text into chunks of size, each overlapping the previous chunk by overlap"""
        chunks, i = [], 0
        while i < len(text):
            chunks.append({"index": len(chunks), "text": text[i:i + size]})
            i += size - overlap
        return chunks

    # ── DLP inspection ─────────────────────────────────────────

    def scan_dlp(self, text: str, action: str = "mask") -> Tuple[str, List[dict]]:
        """Iterate over all DLP_PATTERNS → on detection, apply masking (action=mask) or replace with *** → return (masked_text, detections)"""
        masked_text, detections = text, []
        half = text.translate(_HALFWIDTH)
        for pii_type, pattern in DLP_PATTERNS.items():
            for match in re.finditer(pattern, half):
                original = text[match.start():match.end()]
                masked   = MASK_RULES[pii_type](match.group()) if action == "mask" else "***"
                detections.append({
                    "pii_type":       pii_type,
                    "original_value": original,
                    "masked_value":   masked,
                    "position":       match.start(),
                    "chunk_index":    None,
                })
                masked_text = masked_text.replace(original, masked, 1)
        return masked_text, detections

    # ── DB storage ───────────────────────────────────────────

    def save_scan_log(
            self,
            filename:         str,
            file_type:        str,
            file_size:        int,
            page_count:       Optional[int],
            ocr_confidence:   Optional[float],
            decision:         str,
            blocked_stage:    Optional[int],
            blocked_chunk:    Optional[int],
            blocked_reason:   Optional[str],
            has_pii:          bool,
            pii_count:        int,
            action_taken:     str,
            extract_time:     float,
            scan_time:        float,
            total_time:       float,
            user_id:          Optional[str] = None,
            session_id:       Optional[str] = None,
            query_id:         Optional[str] = None,
    ) -> int:
        """Save the scan result to file_scan_logs and return scan_id"""
        try:
            log = FileScanLog(
                tenant_id        = self.tenant.tenant_id,
                user_id          = user_id,
                session_id       = session_id,
                query_id         = query_id,
                filename         = filename,
                file_type        = file_type,
                file_size        = file_size,
                page_count       = page_count,
                ocr_confidence   = ocr_confidence,
                decision         = decision,
                blocked_stage    = blocked_stage,
                blocked_chunk    = blocked_chunk,
                blocked_reason   = blocked_reason,
                has_pii          = has_pii,
                pii_count        = pii_count,
                action_taken     = action_taken,
                extract_time     = extract_time,
                scan_time        = scan_time,
                total_time       = total_time,
            )
            self.db.add(log)
            self.db.commit()
            self.db.refresh(log)
            return log.scan_id
        except Exception as e:
            logger.error(f"[file] 스캔 로그 저장 오류: {e}")
            self.db.rollback()
            return None

    def update_query_logs_scan_id(self, query_ids: List[str], scan_id: int):
        try:
            from sqlalchemy import text
            # Use IN syntax instead of ANY, and pass query_ids converted to a tuple.
            self.db.execute(
                text("""
                    UPDATE gd.file_chunk_logs
                    SET scan_id = :scan_id
                    WHERE chunk_id IN :query_ids
                """),
                {"scan_id": scan_id, "query_ids": tuple(query_ids)} # convert the list to a tuple
            )
            self.db.commit()
            logger.info(f"[file] chunk_logs scan_id 업데이트 완료 - scan_id: {scan_id}")
        except Exception as e:
            self.db.rollback()
            logger.error(f"[file] chunk_logs scan_id 업데이트 오류: {e}")

    def save_pii_detections(self, scan_id: int, detections: List[dict], page_number: Optional[int] = None):
        """Bulk-save detected PII items to file_pii_detections"""
        try:
            for d in detections:
                self.db.add(FilePiiDetection(
                    scan_id      = scan_id,
                    tenant_id    = self.tenant.tenant_id,
                    pii_type     = d["pii_type"],
                    masked_value = d["masked_value"],
                    page_number  = page_number,
                    chunk_index  = d.get("chunk_index"),
                    position     = d.get("position"),
                ))
            self.db.commit()
        except Exception as e:
            logger.error(f"[file] PII 탐지 저장 오류: {e}")
            self.db.rollback()