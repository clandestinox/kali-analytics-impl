import csv
import io
from datetime import datetime

import pandas as pd
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.models.analytics import AnalyticsExecutionRun, AnalyticsHost, AnalyticsHostResult, AnalyticsVulnerabilitySummary

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _host_dict(h: AnalyticsHost, result: AnalyticsHostResult | None = None) -> dict:
    return {"ip": h.host_ip, "hostname": h.hostname, "os": h.os, "kernel": h.kernel, "segment": h.segment,
            "status": h.general_status, "authenticated_scan_status": h.authenticated_scan_status,
            "last_scan": h.last_scan.isoformat() if h.last_scan else None,
            "root_cause": result.root_cause if result else None, "recommendation": result.recommendation if result else None,
            "console_error": result.console_error if result else None}


@router.get("/dashboard/summary")
async def summary(session: AsyncSession = Depends(get_session)):
    total = await session.scalar(select(func.count(AnalyticsHost.id))) or 0
    auth = await session.scalar(select(func.count(AnalyticsHost.id)).where(AnalyticsHost.authenticated_scan_status == "AUTHENTICATED")) or 0
    success = await session.scalar(select(func.count(AnalyticsHostResult.id)).where(AnalyticsHostResult.status.in_(["SUCCESS", "CHANGED", "OK"]))) or 0
    failed = await session.scalar(select(func.count(AnalyticsHost.id)).where(AnalyticsHost.general_status == "FAILED")) or 0
    unreachable = await session.scalar(select(func.count(AnalyticsHost.id)).where(AnalyticsHost.general_status == "UNREACHABLE")) or 0
    causes = (await session.execute(select(AnalyticsHostResult.root_cause, func.count()).group_by(AnalyticsHostResult.root_cause))).all()
    return {"total_hosts": total, "authenticated_coverage_pct": round(auth * 100 / total, 2) if total else 0,
            "authenticated_hosts": auth, "hardening_success": success, "failed_hosts": failed,
            "unreachable_hosts": unreachable, "root_causes": [{"cause": c or "UNKNOWN", "count": n} for c, n in causes]}


@router.get("/hosts")
async def hosts(status: str | None = None, cause_root: str | None = None, segment: str | None = None,
                playbook: str | None = None, search: str | None = None, page: int = Query(1, ge=1),
                page_size: int = Query(50, ge=1, le=500), session: AsyncSession = Depends(get_session)):
    stmt = select(AnalyticsHost).order_by(AnalyticsHost.host_ip)
    if status: stmt = stmt.where(AnalyticsHost.general_status == status.upper())
    if segment: stmt = stmt.where(AnalyticsHost.segment.ilike(f"%{segment}%"))
    if search: stmt = stmt.where(or_(AnalyticsHost.host_ip.ilike(f"%{search}%"), AnalyticsHost.hostname.ilike(f"%{search}%")))
    if cause_root or playbook:
        stmt = stmt.join(AnalyticsHostResult, AnalyticsHostResult.host_id == AnalyticsHost.id).join(AnalyticsExecutionRun, AnalyticsHostResult.run_id == AnalyticsExecutionRun.id)
        if cause_root: stmt = stmt.where(AnalyticsHostResult.root_cause == cause_root)
        if playbook: stmt = stmt.where(AnalyticsExecutionRun.playbook.ilike(f"%{playbook}%"))
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    result = await session.execute(stmt.offset((page - 1) * page_size).limit(page_size))
    items = []
    for h in result.scalars():
        latest = await session.scalar(select(AnalyticsHostResult).join(AnalyticsExecutionRun, AnalyticsHostResult.run_id == AnalyticsExecutionRun.id).where(AnalyticsHostResult.host_id == h.id).order_by(AnalyticsExecutionRun.executed_at.desc()).limit(1))
        items.append(_host_dict(h, latest))
    return {"items": items, "page": page, "page_size": page_size, "total": total}


@router.get("/hosts/{ip}")
async def host_detail(ip: str, session: AsyncSession = Depends(get_session)):
    host = await session.scalar(select(AnalyticsHost).where(AnalyticsHost.host_ip == ip))
    if not host: return {"ip": ip, "found": False, "history": []}
    results = (await session.execute(select(AnalyticsHostResult, AnalyticsExecutionRun).join(AnalyticsExecutionRun, AnalyticsHostResult.run_id == AnalyticsExecutionRun.id).where(AnalyticsHostResult.host_id == host.id).order_by(AnalyticsExecutionRun.executed_at.desc()))).all()
    return {"found": True, "host": _host_dict(host), "history": [{"run": {"playbook": run.playbook, "target_user": run.target_user, "executed_at": run.executed_at.isoformat() if run.executed_at else None, "source_file": run.source_file}, "result": _host_dict(host, hr)} for hr, run in results]}


@router.get("/export")
async def export(format: str = Query("xlsx", pattern="^(xlsx|csv)$"), session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(AnalyticsHost).order_by(AnalyticsHost.host_ip))
    data = [_host_dict(h) for h in result.scalars()]
    df = pd.DataFrame(data)
    buf = io.BytesIO()
    if format == "csv":
        payload = df.to_csv(index=False).encode("utf-8-sig")
        return StreamingResponse(io.BytesIO(payload), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=analytics_hosts.csv"})
    with pd.ExcelWriter(buf, engine="openpyxl") as writer: df.to_excel(writer, index=False, sheet_name="Analitica")
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=analytics_hosts.xlsx"})
