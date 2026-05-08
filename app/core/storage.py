import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.core.config import settings

class JsonlStore:
    def __init__(self, collection: str):
        """
        collection: 저장소 이름 (예: 'users', 'posts', 'items')
        """
        self.collection = collection
        # settings에 DATA_DIR이 없으면 기본값 'data' 폴더 사용
        data_dir_path = getattr(settings, "DATA_DIR", "data")
        self.data_dir = Path(data_dir_path)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.file_path = self.data_dir / f"{self.collection}.jsonl"

    def read_all(self) -> list[dict]:
        """모든 레코드를 읽어 리스트로 반환"""
        if not self.file_path.exists():
            return []
        
        records = []
        with open(self.file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
        return records

    def find_by_id(self, record_id: str) -> Optional[dict]:
        """ID로 단일 레코드 검색"""
        for record in self.read_all():
            if record.get("id") == record_id:
                return record
        return None

    def find_by_field(self, field: str, value) -> list[dict]:
        """특정 필드 값과 일치하는 레코드 목록 검색"""
        return [r for r in self.read_all() if r.get(field) == value]

    def append(self, record: dict) -> dict:
        """새로운 레코드 추가 (id와 created_at 자동 생성)"""
        if "id" not in record:
            prefix = self.collection[:4]
            record["id"] = f"{prefix}_{uuid.uuid4().hex[:8]}"
        if "created_at" not in record:
            record["created_at"] = datetime.utcnow().isoformat() + "Z"
            
        with open(self.file_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def update(self, record_id: str, updates: dict) -> Optional[dict]:
        """기존 레코드 수정"""
        records = self.read_all()
        updated_record = None
        for i, r in enumerate(records):
            if r.get("id") == record_id:
                records[i].update(updates)
                updated_record = records[i]
                break
                
        if updated_record:
            self._write_all(records)
        return updated_record

    def delete(self, record_id: str) -> bool:
        """레코드 삭제"""
        records = self.read_all()
        filtered = [r for r in records if r.get("id") != record_id]
        if len(filtered) < len(records):
            self._write_all(filtered)
            return True
        return False

    def _write_all(self, records: list[dict]):
        """전체 레코드 덮어쓰기 (내부용)"""
        with open(self.file_path, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")