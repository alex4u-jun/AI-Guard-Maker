from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, text, case

from app.database.connection import get_db
from app.database.models import AIGuardQueryLog, UserRiskScore
from app.core.security import get_current_tenant

router = APIRouter(prefix="/v1/stats", tags=["통계"])

@router.get("/summary")
async def get_summary(
        db: Session = Depends(get_db),
        tenant = Depends(get_current_tenant)
):
    """Overall statistics summary"""
    logs = db.query(AIGuardQueryLog).filter(
        AIGuardQueryLog.tenant_id == tenant.tenant_id
    )
    total      = logs.count()
    attack     = logs.filter(AIGuardQueryLog.decision == "ATTACK").count()
    benign     = logs.filter(AIGuardQueryLog.decision == "BENIGN").count()
    block_rate = round(attack * 100.0 / total, 2) if total > 0 else 0.0

    avg_time = db.query(func.avg(AIGuardQueryLog.total_time)).filter(
        AIGuardQueryLog.tenant_id == tenant.tenant_id
    ).scalar()

    # Block distribution by stage
    stage_dist = {}
    for i in range(1, 6):
        cnt = logs.filter(AIGuardQueryLog.blocked_stage == i).count()
        stage_dist[f"stage{i}"] = cnt

    # Distribution by category
    cat_stats = db.query(
        AIGuardQueryLog.category_id,
        func.count(AIGuardQueryLog.query_id).label("count")
    ).filter(
        AIGuardQueryLog.tenant_id == tenant.tenant_id,
        AIGuardQueryLog.decision == "ATTACK",
        AIGuardQueryLog.category_id != None
    ).group_by(AIGuardQueryLog.category_id).all()

    return {
        "total_queries":      total,
        "attack_count":       attack,
        "benign_count":       benign,
        "block_rate":         block_rate,
        "avg_response_time":  round(float(avg_time), 3) if avg_time else None,
        "stage_distribution": stage_dist,
        "category_distribution": {r.category_id: r.count for r in cat_stats}
    }

@router.get("/user-risk")
async def get_high_risk_users(
        page: int = 1,
        page_size: int = 20,
        db: Session = Depends(get_db),
        tenant = Depends(get_current_tenant)
):
    """List of high-risk users"""
    query = db.query(UserRiskScore).filter(
        UserRiskScore.tenant_id == tenant.tenant_id,
        UserRiskScore.is_high_risk == True
    ).order_by(UserRiskScore.risk_score.desc())

    total = query.count()
    users = query.offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total": total,
        "items": [
            {
                "user_id":            u.user_id,
                "risk_score":         u.risk_score,
                "attack_count":       u.attack_count,
                "attack_count_today": u.attack_count_today,
                "last_attack_dt":     u.last_attack_dt.isoformat() if u.last_attack_dt else None,
                "gradual_attack_count": u.gradual_attack_count,
                "category_counts": {
                    "S1": u.s1_count, "S2": u.s2_count, "S3": u.s3_count,
                    "S4": u.s4_count, "S5": u.s5_count, "S6": u.s6_count, "S7": u.s7_count
                }
            }
            for u in users
        ]
    }

@router.get("/daily")
async def get_daily_stats(
        days: int = 7,
        db:   Session = Depends(get_db),
        tenant        = Depends(get_current_tenant)
):
    """Daily statistics (ORM-based - INTERVAL bug fixed)"""
    from datetime import timedelta
    since = datetime.utcnow() - timedelta(days=days)

    rows = (
        db.query(AIGuardQueryLog)
        .filter(
            AIGuardQueryLog.tenant_id == tenant.tenant_id,
            AIGuardQueryLog.reg_dt   >= since,
            )
        .with_entities(
            func.date(AIGuardQueryLog.reg_dt).label("query_date"),
            func.count().label("total"),
            func.sum(case((AIGuardQueryLog.decision == "ATTACK", 1), else_=0)).label("attack"),
            func.sum(case((AIGuardQueryLog.decision == "BENIGN", 1), else_=0)).label("benign"),
            func.avg(AIGuardQueryLog.total_time).label("avg_time"),
            func.sum(case((AIGuardQueryLog.blocked_stage == 1, 1), else_=0)).label("stage1"),
            func.sum(case((AIGuardQueryLog.blocked_stage == 2, 1), else_=0)).label("stage2"),
            func.sum(case((AIGuardQueryLog.blocked_stage == 3, 1), else_=0)).label("stage3"),
            func.sum(case((AIGuardQueryLog.blocked_stage == 4, 1), else_=0)).label("stage4"),
            func.sum(case((AIGuardQueryLog.blocked_stage == 5, 1), else_=0)).label("stage5"),
        )
        .group_by(func.date(AIGuardQueryLog.reg_dt))
        .order_by(func.date(AIGuardQueryLog.reg_dt).desc())
        .all()
    )

    return {
        "days": days,
        "items": [
            {
                "date":     str(r.query_date),
                "total":    r.total,
                "attack":   int(r.attack),
                "benign":   int(r.benign),
                "avg_time": round(float(r.avg_time), 3) if r.avg_time else None,
                "stage_distribution": {
                    "stage1": int(r.stage1), "stage2": int(r.stage2),
                    "stage3": int(r.stage3), "stage4": int(r.stage4),
                    "stage5": int(r.stage5),
                }
            }
            for r in rows
        ]
    }