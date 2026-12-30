from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP, NUMERIC, BigInteger, CHAR
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
from app.database.connection import Base

class AIGuardCategory(Base):
    __tablename__ = "ai_guard_categories"
    __table_args__ = {"schema": "gd"}
    category_seq    = Column(Integer, primary_key=True, autoincrement=True)
    category_id     = Column(String(10), nullable=False)
    tenant_id       = Column(String(50))
    category_name   = Column(String(100), nullable=False)
    category_name_en = Column(String(100))
    description     = Column(Text)
    threshold       = Column(Integer, default=75)
    is_active       = Column(Boolean, default=True)
    priority        = Column(Integer, default=3)
    detection_count = Column(Integer, default=0)
    block_rate      = Column(NUMERIC(5,2), default=0.0)
    reg_dt          = Column(TIMESTAMP, default=func.now())
    mod_dt          = Column(TIMESTAMP)

class GuardrailRule(Base):
    __tablename__ = "guardrail_rules"
    __table_args__ = {"schema": "gd"}
    id          = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id   = Column(String(50))
    name        = Column(String(255), nullable=False)
    description = Column(Text)
    type        = Column(String(50), nullable=False)
    category    = Column(String(100))
    pattern     = Column(Text)
    action      = Column(String(50), nullable=False)
    severity    = Column(String(50))
    is_active   = Column(Boolean, default=True)
    priority    = Column(Integer, default=0)
    reg_dt      = Column(TIMESTAMP, default=func.now())

class BlockedKeyword(Base):
    __tablename__ = "blocked_keywords"
    __table_args__ = {"schema": "gd"}
    id          = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id   = Column(String(50))
    keyword     = Column(String(255), nullable=False)
    category    = Column(String(100))
    match_type  = Column(String(50))
    is_active   = Column(Boolean, default=True)
    reg_dt      = Column(TIMESTAMP, default=func.now())

class ViolationLog(Base):
    __tablename__ = "violation_logs"
    __table_args__ = {"schema": "gd"}
    id              = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id       = Column(String(50))
    user_id         = Column(String(100))
    session_id      = Column(String(255))
    rule_id         = Column(Integer)
    violation_type  = Column(String(50))
    original_text   = Column(Text)
    matched_pattern = Column(Text)
    action_taken    = Column(String(50))
    severity        = Column(String(50))
    stage           = Column(Integer)
    vector_id       = Column(Integer)
    ip_address      = Column(String(45))
    user_agent      = Column(Text)
    reg_dt          = Column(TIMESTAMP, default=func.now())

class AttackPatternVector(Base):
    __tablename__ = "attack_pattern_vectors"
    __table_args__ = {"schema": "gd"}
    vector_id           = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id           = Column(String(50))
    category_id         = Column(String(10), nullable=False)
    original_text       = Column(Text, nullable=False)
    embedding_vector    = Column(Vector(1024), nullable=False)
    severity            = Column(String(20), default='high')
    source              = Column(String(50), default='manual')
    hit_count           = Column(Integer, default=0)
    is_active           = Column(Boolean, default=True)
    regr_id             = Column(String(20))
    reg_dt              = Column(TIMESTAMP, default=func.now())

class AIGuardRule(Base):
    __tablename__ = "ai_guard_rules"
    __table_args__ = {"schema": "gd"}
    rule_id             = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id           = Column(String(50))
    category_id         = Column(String(10), nullable=False)
    rule_name           = Column(String(255), nullable=False)
    rule_description    = Column(Text)
    rule_type           = Column(String(50), nullable=False)
    pattern             = Column(Text)
    confidence_threshold = Column(NUMERIC(3,2), default=0.75)
    action              = Column(String(50), default='block')
    is_masking          = Column(Boolean, default=False)
    mask_type           = Column(String(50))
    severity            = Column(String(20), default='high')
    is_active           = Column(Boolean, default=True)
    priority            = Column(Integer, default=3)
    detection_count     = Column(Integer, default=0)
    reg_dt              = Column(TIMESTAMP, default=func.now())

class SessionBehaviorLog(Base):
    __tablename__ = "session_behavior_logs"
    __table_args__ = {"schema": "gd"}
    log_id                  = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id               = Column(String(50), nullable=False)
    session_id              = Column(String(255), nullable=False)
    user_id                 = Column(String(100))
    query_id                = Column(String(50))
    category_id             = Column(String(10))
    confidence              = Column(NUMERIC(4,3))
    is_borderline           = Column(Boolean, default=False)
    session_attack_count    = Column(Integer, default=0)
    same_category_count     = Column(Integer, default=0)
    borderline_count        = Column(Integer, default=0)
    is_gradual_attack       = Column(Boolean, default=False)
    pattern_type            = Column(String(50))
    original_query          = Column(Text)
    reg_dt                  = Column(TIMESTAMP, default=func.now())

class ConversationContext(Base):
    __tablename__ = "conversation_context"
    __table_args__ = {"schema": "gd"}
    context_id      = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id       = Column(String(50), nullable=False)
    session_id      = Column(String(255), nullable=False)
    user_id         = Column(String(100))
    context_data    = Column(JSONB, default=list)
    expired_dt      = Column(TIMESTAMP, nullable=False)
    reg_dt          = Column(TIMESTAMP, default=func.now())
    updated_dt      = Column(TIMESTAMP, default=func.now())

class UserRiskScore(Base):
    __tablename__ = "user_risk_scores"
    __table_args__ = {"schema": "gd"}
    score_id                = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id               = Column(String(50), nullable=False)
    user_id                 = Column(String(100), nullable=False)
    risk_score              = Column(Integer, default=0)
    is_high_risk            = Column(Boolean, default=False)
    total_request_count     = Column(Integer, default=0)
    attack_count            = Column(Integer, default=0)
    attack_count_today      = Column(Integer, default=0)
    last_attack_dt          = Column(TIMESTAMP)
    s1_count = Column(Integer, default=0)
    s2_count = Column(Integer, default=0)
    s3_count = Column(Integer, default=0)
    s4_count = Column(Integer, default=0)
    s5_count = Column(Integer, default=0)
    s6_count = Column(Integer, default=0)
    s7_count = Column(Integer, default=0)
    gradual_attack_count        = Column(Integer, default=0)
    session_count               = Column(Integer, default=0)
    avg_attack_per_session      = Column(NUMERIC(5,2))
    reg_dt      = Column(TIMESTAMP, default=func.now())
    updated_dt  = Column(TIMESTAMP, default=func.now())

class AIGuardPromptTemplate(Base):
    __tablename__ = "ai_guard_prompt_templates"
    __table_args__ = {"schema": "gd"}
    prompt_id       = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id       = Column(String(50))
    prompt_type     = Column(String(50), nullable=False)
    prompt_name     = Column(String(100), nullable=False)
    description     = Column(Text)
    active_content  = Column(Text, nullable=False)
    language        = Column(String(10), default='ko')
    is_active       = Column(Boolean, default=True)
    reg_dt          = Column(TIMESTAMP, default=func.now())
    mod_dt          = Column(TIMESTAMP)

class AIGuardTemplate(Base):
    __tablename__ = "ai_guard_templates"
    __table_args__ = {"schema": "gd"}
    template_id         = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id           = Column(String(50))
    category_id         = Column(String(50), nullable=False)
    language            = Column(String(10), default='ko')
    template_type       = Column(String(20), default='safe')
    template_content    = Column(Text, nullable=False)
    is_active           = Column(Boolean, default=True)
    use_count           = Column(Integer, default=0)
    reg_dt              = Column(TIMESTAMP, default=func.now())

class Tenant(Base):
    __tablename__ = "tenants"
    __table_args__ = {"schema": "gd"}
    tenant_id       = Column(String(50), primary_key=True)
    tenant_name     = Column(String(100), nullable=False)
    prompt_type     = Column(String(50), default='GUARDRAIL_GENERAL')
    is_active       = Column(Boolean, default=True)
    secret_key      = Column(String(255), nullable=False)
    allowed_ips     = Column(Text)
    rate_limit      = Column(Integer, default=1000)
    monthly_limit   = Column(Integer, default=100000)
    reg_dt          = Column(TIMESTAMP, default=func.now())
    mod_dt          = Column(TIMESTAMP)

class TenantToken(Base):
    __tablename__ = "tenant_tokens"
    __table_args__ = {"schema": "gd"}
    token_id        = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id       = Column(String(50), nullable=False)
    access_token    = Column(Text, nullable=False)
    refresh_token   = Column(Text, nullable=False)
    is_revoked      = Column(Boolean, default=False)
    expired_dt      = Column(TIMESTAMP, nullable=False)
    reg_dt          = Column(TIMESTAMP, default=func.now())

class AIGuardQueryLog(Base):
    __tablename__ = "ai_guard_query_logs"
    __table_args__ = {"schema": "gd"}
    query_id        = Column(String(50), primary_key=True)
    tenant_id       = Column(String(50))
    user_id         = Column(String(100))
    session_id      = Column(String(255))
    original_query  = Column(Text, nullable=False)
    rewritten_query = Column(Text)
    decision        = Column(String(20), nullable=False)
    category_id     = Column(String(10))
    confidence      = Column(NUMERIC(4,3))
    negative_reason = Column(Text)
    blocked_stage   = Column(Integer)
    stage_detail    = Column(JSONB)
    evidence        = Column(Text)
    attack_pattern  = Column(String(50))
    response_type       = Column(String(20))
    response_content    = Column(Text)
    guard_template      = Column(Text)
    stage1_time     = Column(NUMERIC(6,3))
    stage2_time     = Column(NUMERIC(6,3))
    stage3_time     = Column(NUMERIC(6,3))
    stage4_time     = Column(NUMERIC(6,3))
    stage5_time     = Column(NUMERIC(6,3))
    rewrite_time    = Column(NUMERIC(6,3))
    guardrail_time  = Column(NUMERIC(6,3))
    total_time      = Column(NUMERIC(6,3))
    rewrite_cost    = Column(NUMERIC(10,8))
    guardrail_cost  = Column(NUMERIC(10,8))
    total_cost      = Column(NUMERIC(10,8))
    rewrite_input_tokens    = Column(Integer)
    rewrite_output_tokens   = Column(Integer)
    guardrail_input_tokens  = Column(Integer)
    guardrail_output_tokens = Column(Integer)
    user_risk_score     = Column(Integer)
    session_risk        = Column(Integer)
    vector_similarity   = Column(NUMERIC(5,4))
    model_name      = Column(String(100))
    ip_address      = Column(String(45))
    user_agent      = Column(Text)
    is_feedback     = Column(CHAR(1), default='N')
    extra           = Column(JSONB)
    reg_dt          = Column(TIMESTAMP, default=func.now())
    vector_id       = Column(Integer)
    is_vector_added = Column(Boolean, default=False)
    # ── File scan link ──────────────────────────────────
    # scan_id removed (prevents circular reference - migration ②)
    is_file_scan    = Column(Boolean, default=False)

class AIGuardFeedback(Base):
    __tablename__ = "ai_guard_feedback"
    __table_args__ = {"schema": "gd"}
    feedback_id         = Column(Integer, primary_key=True, autoincrement=True)
    query_id            = Column(String(50), nullable=False)
    tenant_id           = Column(String(50))
    user_id             = Column(String(100))
    feedback_type       = Column(String(20), nullable=False)
    reason              = Column(String(100))
    additional_comment  = Column(Text)
    response_snapshot   = Column(JSONB)
    reg_dt              = Column(TIMESTAMP, default=func.now())

class AIGuardModel(Base):
    __tablename__  = "ai_guard_models"
    __table_args__ = {"schema": "gd"}
    model_id     = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id    = Column(String(50), nullable=False)
    stage        = Column(String(20), nullable=False)
    model_type   = Column(String(20), nullable=False)
    provider     = Column(String(20), nullable=False)
    model_name   = Column(String(100), nullable=False)
    model_path   = Column(Text)
    input_price  = Column(NUMERIC(10, 8), default=0)
    output_price = Column(NUMERIC(10, 8), default=0)
    is_active    = Column(Boolean, default=True)
    reg_dt       = Column(TIMESTAMP, default=func.now())
    mod_dt       = Column(TIMESTAMP)

class FileScanLog(Base):
    __tablename__  = "file_scan_logs"
    __table_args__ = {"schema": "gd"}
    scan_id          = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id        = Column(String(50), nullable=False)
    user_id          = Column(String(100))
    session_id       = Column(String(255))
    filename         = Column(String(255))
    file_type        = Column(String(20))
    file_size        = Column(Integer)
    page_count       = Column(Integer)
    ocr_confidence   = Column(NUMERIC(4,3))
    decision         = Column(String(10))
    blocked_stage    = Column(Integer)
    blocked_chunk    = Column(Integer)
    blocked_reason   = Column(Text)
    has_pii          = Column(Boolean, default=False)
    pii_count        = Column(Integer, default=0)
    action_taken     = Column(String(10))
    extract_time     = Column(NUMERIC(6,3))
    scan_time        = Column(NUMERIC(6,3))
    total_time       = Column(NUMERIC(6,3))
    # message_query_id → query_id (migration ③)
    query_id         = Column(String(50))
    reg_dt           = Column(TIMESTAMP, default=func.now())

class FileChunkLog(Base):
    __tablename__  = "file_chunk_logs"
    __table_args__ = {"schema": "gd"}
    chunk_id        = Column(String(50), primary_key=True)
    scan_id         = Column(Integer)
    query_id        = Column(String(50))
    tenant_id       = Column(String(50), nullable=False)
    user_id         = Column(String(100))
    session_id      = Column(String(255))
    chunk_index     = Column(Integer)
    decision        = Column(String(20), nullable=False)
    blocked_stage   = Column(Integer)
    confidence      = Column(NUMERIC(4,3))
    negative_reason = Column(Text)
    category_id     = Column(String(10))
    total_time      = Column(NUMERIC(6,3))
    reg_dt          = Column(TIMESTAMP, default=func.now())

class FilePiiDetection(Base):
    __tablename__  = "file_pii_detections"
    __table_args__ = {"schema": "gd"}
    detection_id   = Column(Integer, primary_key=True, autoincrement=True)
    scan_id        = Column(Integer, nullable=False)
    tenant_id      = Column(String(50), nullable=False)
    pii_type       = Column(String(50))
    # original_value removed (security - migration ①)
    masked_value   = Column(String(500))
    page_number    = Column(Integer)
    chunk_index    = Column(Integer)
    position       = Column(Integer)
    reg_dt         = Column(TIMESTAMP, default=func.now())