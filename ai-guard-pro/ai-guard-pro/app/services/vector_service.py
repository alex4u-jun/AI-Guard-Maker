"""
Vector embedding / duplicate check service
"""
import logging
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database.models import AttackPatternVector

logger = logging.getLogger(__name__)


class VectorService:

    def __init__(self, db: Session, tenant, bge_model):
        self.db        = db
        self.tenant    = tenant
        self.bge_model = bge_model

    def get_embedding(self, text_input: str) -> list:
        return self.bge_model.encode(text_input, normalize_embeddings=True).tolist()

    def check_vector_duplicate(self, text_input: str, embedding: list, threshold: float = 0.95) -> dict:
        # ① Exact text duplicate
        existing = self.db.query(AttackPatternVector).filter(
            AttackPatternVector.tenant_id     == self.tenant.tenant_id,
            AttackPatternVector.original_text == text_input,
            AttackPatternVector.is_active     == True,
            ).first()
        if existing:
            logger.warning(f"[vector] 텍스트 중복 - vector_id: {existing.vector_id}")
            return {
                "is_duplicate":  True,
                "type":          "text",
                "vector_id":     existing.vector_id,
                "original_text": existing.original_text,
                "similarity":    1.0,
            }

        # ② Vector similarity duplicate
        try:
            vec_str = "[" + ",".join(f"{x:.8f}" for x in embedding) + "]"
            row = self.db.execute(text("""
                SELECT vector_id, original_text,
                       1 - (embedding_vector::vector <=> CAST(:vec AS vector)) AS similarity
                FROM gd.attack_pattern_vectors
                WHERE is_active = true
                  AND tenant_id = :tenant_id
                ORDER BY embedding_vector::vector <=> CAST(:vec AS vector)
                LIMIT 1
            """), {"vec": vec_str, "tenant_id": self.tenant.tenant_id}).fetchone()

            if row and float(row.similarity) >= threshold:
                logger.warning(f"[vector] 벡터 중복 - vector_id: {row.vector_id}, similarity: {row.similarity:.3f}")
                return {
                    "is_duplicate":  True,
                    "type":          "vector",
                    "vector_id":     row.vector_id,
                    "original_text": row.original_text,
                    "similarity":    float(row.similarity),
                }
        except Exception as e:
            logger.error(f"[vector] 유사도 검색 오류: {e}")

        return {"is_duplicate": False, "type": None, "vector_id": None, "original_text": None, "similarity": None}