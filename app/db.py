from typing import List, Optional
from datetime import datetime
from .config import DATABASE_URL
from pathlib import Path
import json

_DB_FILE = Path(DATABASE_URL.replace('sqlite:///', '')) if DATABASE_URL.startswith('sqlite:///') else Path('reports.json')

try:
    from sqlmodel import SQLModel, Field, Session, create_engine, select
    _USE_SQLMODEL = True
except Exception:
    _USE_SQLMODEL = False

if _USE_SQLMODEL:
    engine = create_engine(DATABASE_URL, echo=False)


    class Source(SQLModel, table=True):
        id: Optional[int] = Field(default=None, primary_key=True)
        report_id: Optional[int] = Field(default=None, foreign_key="report.id")
        url: str
        title: Optional[str] = None
        snippet: Optional[str] = None


    class Report(SQLModel, table=True):
        id: Optional[int] = Field(default=None, primary_key=True)
        query: str
        title: Optional[str] = None
        summary: Optional[str] = None
        created_at: datetime = Field(default_factory=datetime.utcnow)
        raw: Optional[str] = None


    def init_db():
        SQLModel.metadata.create_all(engine)


    def get_db_session():
        return Session(engine)


    def create_report(query: str, title: str, summary: str, raw: str, sources: List[dict]) -> int:
        with Session(engine) as session:
            report = Report(query=query, title=title, summary=summary, raw=raw)
            session.add(report)
            session.commit()
            session.refresh(report)
            for s in sources:
                src = Source(report_id=report.id, url=s.get('url'), title=s.get('title'), snippet=(s.get('text') or '')[:500])
                session.add(src)
            session.commit()
            return report.id


    def update_report(report_id: int, title: str = None, summary: str = None, raw: str = None, sources: List[dict] = None):
        with Session(engine) as session:
            report = session.get(Report, report_id)
            if not report:
                return False
            if title is not None:
                report.title = title
            if summary is not None:
                report.summary = summary
            if raw is not None:
                report.raw = raw
            session.add(report)
            if sources:
                # remove existing sources for simplicity
                stmt = select(Source).where(Source.report_id == report_id)
                existing = session.exec(stmt).all()
                for e in existing:
                    session.delete(e)
                for s in sources:
                    src = Source(report_id=report_id, url=s.get('url'), title=s.get('title'), snippet=(s.get('text') or '')[:500])
                    session.add(src)
            session.commit()
            return True


    def get_reports(limit: int = 50):
        with Session(engine) as session:
            stmt = select(Report).order_by(Report.created_at.desc()).limit(limit)
            results = session.exec(stmt).all()
            out = []
            for r in results:
                out.append({"id": r.id, "query": r.query, "title": r.title, "summary": r.summary, "created_at": r.created_at.isoformat()})
            return out


    def get_report(report_id: int):
        with Session(engine) as session:
            report = session.get(Report, report_id)
            if not report:
                return None
            stmt = select(Source).where(Source.report_id == report_id)
            sources = session.exec(stmt).all()
            return {"id": report.id, "query": report.query, "title": report.title, "summary": report.summary, "raw": report.raw, "created_at": report.created_at.isoformat(), "sources": [{"url": s.url, "title": s.title, "snippet": s.snippet} for s in sources]}
else:
    # lightweight JSON-file fallback storage for environments without sqlmodel
    def init_db():
        if not _DB_FILE.exists():
            _DB_FILE.write_text(json.dumps({"reports": [], "next_id": 1}), encoding='utf-8')


    def _read_db():
        init_db()
        try:
            txt = _DB_FILE.read_text(encoding='utf-8')
            return json.loads(txt)
        except UnicodeDecodeError:
            # try to salvage by decoding with replacement, then rewrite clean utf-8 file
            try:
                raw = _DB_FILE.read_bytes()
                txt = raw.decode('utf-8', errors='replace')
                data = json.loads(txt)
                _DB_FILE.write_text(json.dumps(data, indent=2), encoding='utf-8')
                return data
            except Exception:
                # backup corrupted file and reinitialize a fresh DB
                bak = _DB_FILE.with_suffix(_DB_FILE.suffix + '.bak')
                try:
                    _DB_FILE.replace(bak)
                except Exception:
                    pass
                _DB_FILE.write_text(json.dumps({"reports": [], "next_id": 1}), encoding='utf-8')
                return {"reports": [], "next_id": 1}
        except json.JSONDecodeError:
            # corrupted JSON; back it up and start fresh
            bak = _DB_FILE.with_suffix(_DB_FILE.suffix + '.bak')
            try:
                _DB_FILE.replace(bak)
            except Exception:
                pass
            _DB_FILE.write_text(json.dumps({"reports": [], "next_id": 1}), encoding='utf-8')
            return {"reports": [], "next_id": 1}


    def _write_db(data):
        _DB_FILE.write_text(json.dumps(data, indent=2), encoding='utf-8')


    def create_report(query: str, title: str, summary: str, raw: str, sources: List[dict]) -> int:
        data = _read_db()
        rid = data.get("next_id", 1)
        now = datetime.utcnow().isoformat()
        rpt = {"id": rid, "query": query, "title": title, "summary": summary, "raw": raw, "created_at": now, "sources": [{"url": s.get('url'), "title": s.get('title'), "snippet": (s.get('text') or '')[:500]} for s in sources]}
        data.setdefault("reports", []).insert(0, rpt)
        data["next_id"] = rid + 1
        _write_db(data)
        return rid


    def update_report(report_id: int, title: str = None, summary: str = None, raw: str = None, sources: List[dict] = None):
        data = _read_db()
        reports = data.get("reports", [])
        for r in reports:
            if r["id"] == report_id:
                if title is not None:
                    r["title"] = title
                if summary is not None:
                    r["summary"] = summary
                if raw is not None:
                    r["raw"] = raw
                if sources is not None:
                    r["sources"] = [{"url": s.get('url'), "title": s.get('title'), "snippet": (s.get('text') or '')[:500]} for s in sources]
                _write_db(data)
                return True
        return False


    def get_reports(limit: int = 50):
        data = _read_db()
        out = []
        for r in data.get("reports", [])[:limit]:
            out.append({"id": r["id"], "query": r["query"], "title": r.get("title"), "summary": r.get("summary"), "created_at": r.get("created_at")})
        return out


    def get_report(report_id: int):
        data = _read_db()
        for r in data.get("reports", []):
            if r["id"] == report_id:
                return r
        return None
