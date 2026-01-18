"""
Exchange Rate Router - Fetches USD/DOP exchange rate from InfoDolar.com.do
(Sources data from Banco Central de la República Dominicana)
"""

import re
from datetime import datetime

import httpx
from bs4 import BeautifulSoup
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/exchange-rate", tags=["exchange-rate"])


class ExchangeRateResponse(BaseModel):
    """Response model for exchange rate data"""

    buy_rate: float
    sell_rate: float
    date: str
    source: str = "Promedio Bancos RD"


@router.get("/usd-dop", response_model=ExchangeRateResponse)
async def get_usd_dop_exchange_rate() -> ExchangeRateResponse:
    """
    Fetch current USD to DOP exchange rate.
    Uses InfoDolar.com.do which sources from Banco Central.

    Returns:
        ExchangeRateResponse with buy_rate, sell_rate, and date
    """
    try:
        url = "https://www.infodolar.com.do/"

        async with httpx.AsyncClient() as client:
            response = await client.get(
                url,
                timeout=10.0,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
                },
            )
            response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Find all cells with exchange rate data
        rate_cells = soup.find_all("td", class_="colCompraVenta")

        rates = []
        for cell in rate_cells:
            data_order = cell.get("data-order", "")
            # Extract numeric value from data-order="$62.39"
            match = re.search(r"\$?([\d.]+)", data_order)
            if match:
                rate = float(match.group(1))
                # Valid DOP rates are typically between 50-70
                if 50 <= rate <= 70:
                    rates.append(rate)

        # First two valid rates are Banco Central's buy and sell
        if len(rates) >= 2:
            buy_rate = rates[0]
            sell_rate = rates[1]
        else:
            raise HTTPException(
                status_code=503,
                detail="Could not parse exchange rate from InfoDolar",
            )

        return ExchangeRateResponse(
            buy_rate=buy_rate,
            sell_rate=sell_rate,
            date=datetime.now().strftime("%Y-%m-%d"),
        )

    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503, detail=f"Error fetching exchange rate: {str(e)}"
        ) from e
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=503,
            detail=f"InfoDolar returned error: {e.response.status_code}",
        ) from e
