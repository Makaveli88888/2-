import asyncio
from decimal import Decimal, InvalidOperation

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from app.predictive.client import PolymarketDataClient
from app.predictive.engine import PredictiveConsensusEngine
from app.predictive.paper import PaperTradingEngine
from app.predictive.store import PredictiveStore
from app.config import get_settings
from app.risk.config import GuardianConfig
from app.risk.guardian import GuardianAngel
from app.risk.models import RiskRequest, RiskOutcome

router = APIRouter(prefix="/api/predictive", tags=["JOKER Predictive Engine"])
settings = get_settings()
store = PredictiveStore(settings.database_path)
guardian = GuardianAngel(config=GuardianConfig(), whitelist=settings.allowed_guardian_markets)


class PaperOrderRequest(BaseModel):
    market_id: str = Field(min_length=1, max_length=128)
    token_id: str = Field(min_length=1, max_length=128, pattern=r"^[0-9]+$")
    side: str = Field(pattern=r"^(buy|sell)$")
    limit_price: str = Field(min_length=1, max_length=32)
    size: str = Field(min_length=1, max_length=32)


@router.get("/health")
def predictive_health():
    return {"engine": "JOKER PREDICTIVE ENGINE", "version": "0.1.0",
            "mode": "paper", "live_execution": False}


@router.get("/markets")
def markets(limit: int = Query(100, ge=1, le=100), offset: int = Query(0, ge=0)):
    client = PolymarketDataClient()
    try:
        rows = client.list_markets(limit=limit, offset=offset)
        return {"count": len(rows), "limit": limit, "offset": offset,
                "next_offset": offset + len(rows) if len(rows) == limit else None,
                "markets": [{"market_id": m.market_id, "question": m.question,
                    "slug": m.slug, "volume_24h": str(m.volume), "liquidity": str(m.liquidity),
                    "outcome_prices": [str(p) for p in m.outcome_prices],
                    "token_ids": m.token_ids} for m in rows]}
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Polymarket market discovery failed") from exc
    finally:
        client.close()


@router.post("/scan")
def scan(pages: int = Query(1, ge=1, le=10),
         page_size: int = Query(100, ge=1, le=100),
         offset: int = Query(0, ge=0),
         book_limit: int = Query(10, ge=0, le=20)):
    client = PolymarketDataClient()
    engine = PredictiveConsensusEngine(store)
    all_signals = []
    scanned = 0
    book_errors = 0
    try:
        for page in range(pages):
            page_offset = offset + page * page_size
            rows = client.list_markets(limit=page_size, offset=page_offset)
            if not rows:
                break
            for market in rows:
                books = {}
                if scanned < book_limit:
                    for outcome_index, token_id in enumerate(market.token_ids[:len(market.outcome_prices)]):
                        try:
                            books[outcome_index] = client.get_order_book(token_id)
                        except Exception:
                            book_errors += 1
                all_signals.extend(engine.observe(market, books=books))
                scanned += 1
            if len(rows) < page_size:
                break
        next_offset = offset + scanned if scanned else None
        return {"mode": "paper", "live_execution": False, "markets_scanned": scanned,
                "markets_with_book_attempts": min(scanned, book_limit),
                "book_read_errors": book_errors, "start_offset": offset,
                "next_offset": next_offset, "signals": all_signals,
                "model": "consensus_momentum_baseline_v0.1",
                "warning": "Heuristic baseline; not calibrated and not investment advice."}
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Polymarket scan failed") from exc
    finally:
        client.close()


@router.post("/paper/orders")
def paper_order(request: PaperOrderRequest):
    client = PolymarketDataClient()
    try:
        try:
            limit_price = Decimal(request.limit_price)
            size = Decimal(request.size)
            if not limit_price.is_finite() or not size.is_finite() or limit_price <= 0 or size <= 0:
                raise ValueError("price and size must be finite and positive")
            notional = limit_price * size
        except (InvalidOperation, ValueError) as exc:
            raise HTTPException(status_code=422, detail="Invalid paper order price or size") from exc

        book = client.get_order_book(request.token_id)
        levels = book.asks if request.side == "buy" else book.bids
        depth_usd = sum((price * level_size for price, level_size in levels), Decimal("0"))
        # Predictive v0.1 is explicitly uncalibrated. Never invent a calibrated score.
        risk_request = RiskRequest(
            source="user", market_id=request.market_id, side=request.side.upper(),
            size_usd=notional, confidence_calibrated=0.0,
            orderbook_depth_usd=depth_usd,
            metadata={"execution_mode": "paper", "token_id": request.token_id},
        )
        decision = asyncio.run(guardian.evaluate(risk_request))
        from app.main import audit_log
        audit_log.append("guardian_decision", request.market_id, decision.decision.value,
                         {"request_id": str(decision.request_id),
                          "rules": [item.model_dump() for item in decision.rule_results]})
        if decision.decision != RiskOutcome.ALLOW:
            raise HTTPException(status_code=403, detail={
                "message": "Guardian Angel denied paper order; market allowlist and calibrated model confidence are required",
                "decision": decision.model_dump(mode="json"),
            })
        engine = PaperTradingEngine(store)
        return engine.submit_limit(market_id=request.market_id, token_id=request.token_id,
            side=request.side, limit_price=request.limit_price, size=request.size, book=book)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Paper order simulation failed") from exc
    finally:
        client.close()
