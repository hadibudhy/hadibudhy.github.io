from dataclasses import asdict
import hmac
import os

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

from .schemas import Complaint
from .service import default_service

app = FastAPI(title="ComplaintFlow", version="0.1.0")
service = default_service(os.getenv("COMPLAINTFLOW_DB_PATH", "complaintflow.db"))


def verify_api_token(authorization: str | None = Header(default=None)) -> None:
    """Enforce Bearer auth when COMPLAINTFLOW_API_TOKEN is configured.

    ComplaintFlow is a local reference service by default. Before exposing it
    on any shared or external network, set COMPLAINTFLOW_API_TOKEN to a strong
    random secret (>= 32 chars).
    """
    expected = os.getenv("COMPLAINTFLOW_API_TOKEN", "")
    if not expected:
        return
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )
    provided = authorization[7:]
    if not hmac.compare_digest(provided, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
        )


class TriageRequest(BaseModel):
    complaint_id: str = Field(min_length=1, max_length=100)
    text: str = Field(default="", max_length=10000)
    product: str | None = None
    issue: str | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "complaintflow"}


@app.post("/triage", dependencies=[Depends(verify_api_token)])
def triage(request: TriageRequest) -> dict:
    result = service.triage(Complaint(request.complaint_id, request.text, request.product, request.issue))
    return asdict(result)
