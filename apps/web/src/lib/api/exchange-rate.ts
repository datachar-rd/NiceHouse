/**
 * Exchange Rate API Client
 * Fetches USD/DOP exchange rate from Banco Central via our API
 */

export interface ExchangeRate {
  buy_rate: number
  sell_rate: number
  date: string
  source: string
}

/**
 * Fetch current USD to DOP exchange rate
 * @returns Exchange rate data from Banco Central
 */
export async function fetchExchangeRate(): Promise<ExchangeRate> {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'
  const response = await fetch(`${apiUrl}/exchange-rate/usd-dop`, {
    next: { revalidate: 300 }, // Cache for 5 minutes
  })

  if (!response.ok) {
    throw new Error('Failed to fetch exchange rate')
  }

  return response.json()
}
