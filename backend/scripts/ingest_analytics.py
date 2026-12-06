"""Idempotent ingestion for the analytics source workbooks."""
import os, re, sys
from datetime import datetime
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.database import Base
from app.models.analytics import AnalyticsHost, AnalyticsExecutionRun, AnalyticsHostResult, AnalyticsVulnerabilitySummary

ROOT = Path(os.getenv("ANALYTICS_STAGING", "/app/analytics_staging"))
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")

def text(v): return "" if pd.isna(v) else str(v).strip()
def norm(v): return re.sub(r"[^a-z0-9]+", "", text(v).lower())
def ip_of(v):
    m=IP_RE.search(text(v)); return m.group(0) if m else None
def root_cause(s):
    s=s.lower()
    if "read-only" in s or "readonly" in s or "solo lectura" in s: return "RO_FILESYSTEM"
    if "permission denied" in s or "publickey" in s or "ssh authentication" in s: return "SSH_AUTHENTICATION"
    if "sudo" in s or "requiretty" in s or "sudoers" in s: return "SUDO_ESCALATION"
    if "syntaxerror" in s or "python 2.4" in s or "python 2.5" in s: return "PYTHON_INCOMPATIBLE"
    if "known_hosts" in s or "ecdsa" in s or "host key" in s: return "HOST_KEY_MISMATCH"
    if "timeout" in s or "unreachable" in s or "firewall" in s: return "CONNECTIVITY"
    return None
def recommendation(c):
    return {"RO_FILESYSTEM":"Validar almacenamiento y ejecutar mount -o remount,rw /.","SSH_AUTHENTICATION":"Validar llave, usuario y permisos; limpiar la entrada conocida solo tras verificar la huella.","SUDO_ESCALATION":"Revisar sudoers, NOPASSWD y requiretty; ampliar timeout de escalación.","PYTHON_INCOMPATIBLE":"Usar intérprete soportado o un módulo compatible con la versión legacy.","HOST_KEY_MISMATCH":"Verificar la huella con el dueño del activo antes de corregir known_hosts.","CONNECTIVITY":"Validar ruta, firewall y disponibilidad TCP/22."}.get(c)
def header_frame(path, sheet):
    try:
        raw=pd.read_excel(path, sheet_name=sheet, header=None, dtype=object)
    except Exception:
        raw=pd.read_csv(path, header=None, dtype=object, sep=None, engine="python", encoding="utf-8-sig")
    for i in range(min(len(raw), 25)):
        vals=[norm(x) for x in raw.iloc[i].tolist()]
        if any(x in vals for x in ("ip","ipaddress","direccionip")) and any("host" in x or "servidor" in x for x in vals):
            df=raw.iloc[i+1:].copy(); df.columns=[text(x) or f"col_{j}" for j,x in enumerate(raw.iloc[i])]; return df
    return None
def status_for(s):
    s=s.lower()
    if "unreachable" in s: return "UNREACHABLE"
    if "failed" in s or "fail" in s: return "FAILED"
    if "changed" in s or "ok" in s or "autenticado" in s: return "SUCCESS"
    return "PARTIAL"
def ingest_file(session, path):
    try: sheets=pd.ExcelFile(path).sheet_names
    except Exception: sheets=["CSV"]
    run_key=path.name
    run=session.scalar(select(AnalyticsExecutionRun).where(AnalyticsExecutionRun.run_key==run_key))
    if not run:
        user="unixfif" if "unixfif" in path.name.lower() else ("usrhard_fif" if "usrhard" in path.name.lower() else ("hyv_scan_unix" if "hyv" in path.name.lower() or "v3" in path.name.lower() else None))
        run=AnalyticsExecutionRun(run_key=run_key, playbook=path.stem, executed_at=datetime.now(), target_user=user, source_file=path.name); session.add(run); session.flush()
    elif session.scalar(select(AnalyticsHostResult.id).where(AnalyticsHostResult.run_id == run.id)):
        if "ANALISIS_ScanAutenticado" in path.name and not session.scalar(select(AnalyticsVulnerabilitySummary.id).where(AnalyticsVulnerabilitySummary.source_file == path.name)):
            try:
                summary = pd.read_excel(path, sheet_name="Resumen serie")
                for _, r in summary.iterrows():
                    period = text(r.get("Periodo"))
                    if period and period != "nan":
                        session.add(AnalyticsVulnerabilitySummary(period=period, source_file=path.name, coverage_pct=float(r.get("% aut / universo") or 0) * 100, unique_ips=int(r.get("Escaneados") or 0), total_findings=0))
                session.commit()
            except Exception:
                session.rollback()
        return 0
    if "ANALISIS_ScanAutenticado" in path.name and not session.scalar(select(AnalyticsVulnerabilitySummary.id).where(AnalyticsVulnerabilitySummary.source_file == path.name)):
        try:
            summary = pd.read_excel(path, sheet_name="Resumen serie")
            for _, r in summary.iterrows():
                period = text(r.get("Periodo"))
                if period and period != "nan":
                    session.add(AnalyticsVulnerabilitySummary(period=period, source_file=path.name,
                        coverage_pct=float(r.get("% aut / universo") or 0) * 100,
                        unique_ips=int(r.get("Escaneados") or 0), total_findings=0))
        except Exception:
            pass
    count=0
    for sheet in sheets:
        df=header_frame(path, sheet)
        if df is None: continue
        for _, row in df.iterrows():
            vals=[text(x) for x in row.tolist()]
            ip=next((ip_of(x) for x in vals[:5] if ip_of(x)), None)
            if not ip: continue
            mapping={norm(c):text(v) for c,v in row.items()}
            hostname=next((mapping[k] for k in mapping if "hostname" in k or k=="host"), None)
            os_name=next((mapping[k] for k in mapping if k in ("so","familiaso","detectedos")), None)
            segment=next((mapping[k] for k in mapping if k in ("segmento","ambiente","site","alojamiento")), None)
            all_text=" | ".join(vals); cause=root_cause(all_text); status=status_for(all_text)
            host=session.scalar(select(AnalyticsHost).where(AnalyticsHost.host_ip==ip))
            if not host: host=AnalyticsHost(host_ip=ip, hostname=hostname, os=os_name, segment=segment); session.add(host); session.flush()
            else:
                host.hostname=host.hostname or hostname; host.os=host.os or os_name; host.segment=host.segment or segment
            if "autenticado" in all_text.lower(): host.authenticated_scan_status="AUTHENTICATED"
            session.add(AnalyticsHostResult(host_id=host.id, run_id=run.id, status=status, root_cause=cause, recommendation=recommendation(cause), console_error=all_text[:4000], source_file=path.name))
            host.general_status=status; count+=1
    return count
def main():
    url=os.getenv("DATABASE_URL", "postgresql+asyncpg://eidap:eidap_change_me@postgres:5432/eidap").replace("+asyncpg", "")
    engine=create_engine(url); Base.metadata.create_all(engine)
    with Session(engine) as s:
        total=sum(ingest_file(s,p) for p in ROOT.iterdir() if p.is_file() and p.suffix.lower() in (".xlsx",".csv")); s.commit(); print(f"ingested={total}")
if __name__=="__main__": main()
