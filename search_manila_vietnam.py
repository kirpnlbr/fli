#!/usr/bin/env python3
"""Search for cheap flights from Manila to Vietnam covering Oct 23-25, 2026.

Requirements:
- Economy class, 2 passengers, round-trip
- Max 6 days trip duration
- Below 10,000 PHP per person
- Check-in baggage included in price
- Same airline for both outbound and return
- Flexible dates search
"""

import json
import sys
from datetime import datetime

from fli.models import DateSearchFilters
from fli.models.google_flights.base import (
    Airport,
    BagsFilter,
    FlightSegment,
    MaxStops,
    PassengerInfo,
    SeatType,
    TripType,
)
from fli.search.dates import SearchDates

# Vietnam destinations
DESTINATIONS = {
    "SGN": "Ho Chi Minh City",
    "HAN": "Hanoi",
    "DAD": "Da Nang",
}

# Search parameters
START_DATE = "2026-10-18"  # Search from Oct 18
END_DATE = "2026-10-25"    # to Oct 25 (to cover Oct 23-25 in trip)
TRIP_DURATIONS = [3, 4, 5, 6]  # Try all durations up to 6 days
PRICE_LIMIT = 10000  # PHP per person
PASSENGERS = 2


def search_dates_for_destination(dest_code: str, dest_name: str, duration: int):
    """Search for cheap dates to a Vietnam destination."""
    origin = Airport.MNL
    destination = Airport[dest_code]

    # Build flight segments
    segments = [
        FlightSegment(
            departure_airport=[[origin, 0]],
            arrival_airport=[[destination, 0]],
            travel_date=START_DATE,
            time_restrictions=None,
            selected_flight=None,
        ),
        FlightSegment(
            departure_airport=[[destination, 0]],
            arrival_airport=[[origin, 0]],
            travel_date=START_DATE,  # Will be adjusted by duration
            time_restrictions=None,
            selected_flight=None,
        ),
    ]

    filters = DateSearchFilters(
        trip_type=TripType.ROUND_TRIP,
        passenger_info=PassengerInfo(adults=PASSENGERS),
        flight_segments=segments,
        stops=MaxStops.ANY,
        seat_type=SeatType.ECONOMY,
        airlines=None,
        from_date=START_DATE,
        to_date=END_DATE,
        duration=duration,
        bags=BagsFilter(checked_bags=1, carry_on=False),  # 1 checked bag per person
    )

    search_client = SearchDates()
    return search_client.search(filters)


def main():
    all_results = []

    for dest_code, dest_name in DESTINATIONS.items():
        for duration in TRIP_DURATIONS:
            print(f"\n{'='*70}")
            print(f"Searching MNL -> {dest_code} ({dest_name}) | {duration}-day round trip")
            print(f"{'='*70}")

            try:
                results = search_dates_for_destination(dest_code, dest_name, duration)

                if not results:
                    print("  No results found.")
                    continue

                # Sort by price
                results.sort(key=lambda x: x.price)

                for r in results:
                    # Price is per person
                    per_person = r.price
                    total = r.price * PASSENGERS

                    if per_person > PRICE_LIMIT:
                        continue

                    dates_str = " -> ".join(d.strftime("%a %b %d") for d in r.date)
                    currency = r.currency or "PHP"
                    print(f"  {dates_str} | {currency} {per_person:,.0f}/person | "
                          f"{currency} {total:,.0f} total (2 pax)")
                    all_results.append({
                        "destination": f"{dest_code} ({dest_name})",
                        "dates": dates_str,
                        "duration": duration,
                        "price_per_person": per_person,
                        "total_price": total,
                        "currency": currency,
                    })

            except Exception as e:
                print(f"  Error: {e}")

    # Summary
    if all_results:
        all_results.sort(key=lambda x: x["price_per_person"])
        print(f"\n\n{'='*70}")
        print(f"TOP RESULTS UNDER {PRICE_LIMIT:,} PHP/person (sorted by price)")
        print(f"{'='*70}")
        for r in all_results[:20]:
            print(f"  {r['destination']:30s} | {r['dates']:30s} | "
                  f"{r['duration']}d | {r['currency']} {r['price_per_person']:,.0f}/pax | "
                  f"{r['currency']} {r['total_price']:,.0f} total")
    else:
        print("\nNo flights found under the price limit.")

    print(f"\n⚠️  NOTE: Prices shown include 1 checked bag per person.")
    print(f"⚠️  To ensure same airline on both legs, check specific flights with:")
    print(f"   uv run fli flights MNL <DEST> <DATE> -R <RETURN_DATE> -c ECONOMY --bags 1")
    print(f"   Then filter results for same airline on outbound and return.")


if __name__ == "__main__":
    main()
