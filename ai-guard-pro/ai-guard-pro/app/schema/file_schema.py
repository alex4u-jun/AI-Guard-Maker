"""
File scan guardrail schemas
"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class PiiDetection(BaseModel):
    pii_type:    str
    masked_value: str
    page_number:  Optional[int] = None
    chunk_index:  Optional[int] = None
    position:     Optional[int] = None


class FileGuardrailResult(BaseModel):
    decision:      str             # ATTACK / BENIGN
    blocked_stage: Optional[int]   = None
    blocked_chunk: Optional[int]   = None
    reason:        Optional[str]   = None


class FileDlpResult(BaseModel):
    has_pii:    bool
    pii_count:  int
    detections: List[PiiDetection] = []


class FileScanResult(BaseModel):
    scan_id:          Optional[int]  = None
    filename:         str
    file_type:        str
    file_size:        int
    page_count:       Optional[int]   = None
    ocr_confidence:   Optional[float] = None
    status:           str             # BLOCK / PASS
    action_taken:     str             # mask / block / pass
    extracted_text:   Optional[str]   = None
    masked_text:      Optional[str]   = None
    guardrail_result: Optional[FileGuardrailResult] = None
    dlp_result:       Optional[FileDlpResult]       = None
    extract_time:     Optional[float] = None
    scan_time:        Optional[float] = None
    total_time:       Optional[float] = None


class FileScanResponse(BaseModel):
    overall:      str              # BLOCK / PASS
    file_count:   int
    files:        List[FileScanResult]
    total_time:   float